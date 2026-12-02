"""Punto de guardado (último jefe vencido) y progreso del jugador entre partidas.

Los dos viven opcionales dentro de `SaveData` (game/save.py). El progreso se
guarda al morir, al abandonar y al vencer un jefe; "Continuar" lo restaura en
el nivel de juego siguiente al último jefe vencido, con vida llena y sin
enemigos. Sin dibujado.

Las mejoras se guardan como niveles (`{"damage": 3}`) y al continuar se vuelven
a aplicar una por una: así los stats salen de las definiciones actuales y no
de números viejos guardados.
"""

from collections.abc import Mapping
from dataclasses import dataclass, field

from game import config
from game.level_up import LevelUpChoices
from game.player import Player
from game.skill_defs import SKILL_DEFS, SKILL_UPGRADE_DEFS, SkillDef, SkillUpgradeDef
from game.skill_reward import SkillReward
from game.skills import SkillSlots
from game.upgrade_defs import UPGRADE_DEFS, UpgradeDef
from game.upgrades import Modifiers, apply_upgrade, at_hard_cap
from game.validation import require, require_known
from game.weapon_defs import WEAPON_DEFS, WeaponDef
from game.weapons import Weapon, create_weapon
from game.xp import Experience, xp_to_next


@dataclass(frozen=True)
class Checkpoint:
    """Último jefe vencido: su nivel de juego. Se continúa en el siguiente."""

    boss_level: int

    def __post_init__(self) -> None:
        _require_int("punto de guardado", "boss_level", self.boss_level, minimum=1)

    @property
    def next_level(self) -> int:
        return self.boss_level + 1


@dataclass(frozen=True)
class RunProgress:
    """Lo que el jugador conserva: nivel, XP, mejoras elegidas, armas y habilidades.

    `pending_choices` son subidas de nivel que todavía no eligieron mejora y
    `skill_rewards`, jefes vencidos que todavía no eligieron recompensa (se
    ofrecen al continuar). `skills` va en el orden de los espacios (Q, E), cada
    una con los niveles de sus mejoras. Los consumibles se suman cuando existan.
    """

    player_level: int = 1
    xp: int = 0
    upgrades: Mapping[str, int] = field(default_factory=dict)
    weapons: tuple[str, ...] = (config.STARTING_WEAPON,)
    pending_choices: int = 0
    skills: Mapping[str, Mapping[str, int]] = field(default_factory=dict)
    skill_rewards: int = 0

    def validate(
        self,
        upgrade_defs: Mapping[str, UpgradeDef] = UPGRADE_DEFS,
        weapon_defs: Mapping[str, WeaponDef] = WEAPON_DEFS,
    ) -> None:
        """Falla con DefinitionError si algo no cierra con las definiciones actuales."""
        owner = "progreso del jugador"
        _require_int(owner, "player_level", self.player_level, minimum=1)
        _require_int(owner, "xp", self.xp, minimum=0)
        _require_int(owner, "pending_choices", self.pending_choices, minimum=0)
        needed = xp_to_next(self.player_level, config.XP_BASE, config.XP_EXPONENT)
        require(self.xp < needed, owner, f"xp {self.xp} no entra en el nivel (pide {needed})")
        for uid, level in self.upgrades.items():
            require_known(owner, "mejora", uid, upgrade_defs)
            _require_int(owner, f"upgrades.{uid}", level, minimum=1)
            d = upgrade_defs[uid]
            require(
                d.hard_max_level is None or level <= d.hard_max_level,
                owner,
                f"mejora {uid!r} pasa su techo duro ({level})",
            )
        for wid in self.weapons:
            require_known(owner, "arma", wid, weapon_defs)
        _require_int(owner, "skill_rewards", self.skill_rewards, minimum=0)
        validate_skills(owner, self.skills)

    def __post_init__(self) -> None:
        self.validate()


def validate_skills(
    owner: str,
    skills: Mapping[str, Mapping[str, int]],
    skill_defs: Mapping[str, SkillDef] = SKILL_DEFS,
    upgrade_defs: Mapping[str, SkillUpgradeDef] = SKILL_UPGRADE_DEFS,
) -> None:
    n = len(skills)
    require(n <= config.SKILL_SLOTS, owner, f"{n} habilidades (hay {config.SKILL_SLOTS} espacios)")
    for sid, levels in skills.items():
        require_known(owner, "habilidad", sid, skill_defs)
        for uid, level in levels.items():
            require_known(owner, "mejora de habilidad", uid, upgrade_defs)
            u = upgrade_defs[uid]
            require(u.skill == sid, owner, f"la mejora {uid!r} no es de {sid!r}")
            _require_int(owner, f"skills.{sid}.{uid}", level, minimum=1)
            require(level <= u.max_level, owner, f"mejora {uid!r} pasa su tope ({level})")


def _require_int(owner: str, name: str, value: object, minimum: int) -> None:
    ok = isinstance(value, int) and not isinstance(value, bool) and value >= minimum
    require(ok, owner, f"{name} debe ser un entero >= {minimum} (es {value!r})")


def apply_upgrade_levels(
    levels: Mapping[str, int],
    player: Player,
    mods: Modifiers,
    into: dict[str, int],
    defs: Mapping[str, UpgradeDef] = UPGRADE_DEFS,
) -> None:
    """Vuelve a aplicar las mejoras elegidas, nivel por nivel, como si se eligieran de nuevo."""
    for uid, level in levels.items():
        for _ in range(level):
            if at_hard_cap(into.get(uid, 0), defs[uid]):
                break
            apply_upgrade(uid, player, mods, into, defs)


def snapshot(
    experience: Experience,
    choices: LevelUpChoices,
    weapons: list[Weapon],
    skills: SkillSlots,
    reward: SkillReward,
) -> RunProgress:
    """El progreso del jugador en este momento de la partida."""
    return RunProgress(
        player_level=experience.level,
        xp=experience.xp,
        upgrades=dict(choices.levels),
        weapons=tuple(w.id for w in weapons),
        pending_choices=choices.pending,
        skills={s.id: dict(s.levels) for s in skills.slots if s is not None},
        skill_rewards=reward.pending,
    )


def restore(  # noqa: PLR0913, PLR0917 - cada parte de la partida que guarda el progreso
    progress: RunProgress,
    player: Player,
    experience: Experience,
    choices: LevelUpChoices,
    skills: SkillSlots,
    reward: SkillReward,
) -> list[Weapon]:
    """Aplica el progreso a una partida recién creada y devuelve sus armas.

    Va después de las mejoras permanentes. Termina con vida llena y las
    habilidades listas para usar.
    """
    experience.level, experience.xp = progress.player_level, progress.xp
    apply_upgrade_levels(progress.upgrades, player, choices.mods, choices.levels, choices.defs)
    choices.pending = progress.pending_choices
    for slot, (sid, levels) in enumerate(progress.skills.items()):
        skills.equip(sid, slot).levels = dict(levels)
    reward.pending = progress.skill_rewards
    player.hp = player.max_hp
    return [create_weapon(wid) for wid in progress.weapons]
