"""Punto de guardado (último jefe vencido) y progreso del jugador entre partidas.

Los dos viven opcionales dentro de `SaveData` (game/core/save.py). El progreso se
guarda al morir, al abandonar y al vencer un jefe; "Continuar" lo restaura en
el nivel de juego siguiente al último jefe vencido, con vida llena y sin
enemigos. Sin dibujado.

Las mejoras se guardan como niveles (`{"damage": 3}`) y al continuar se vuelven
a aplicar una por una: así los stats salen de las definiciones actuales y no
de números viejos guardados.
"""

from collections.abc import Mapping
from dataclasses import dataclass, field

from game.combat import combat_config
from game.combat.weapon_defs import WEAPON_DEFS, WeaponDef
from game.combat.weapons import Weapon, create_weapon
from game.core.validation import require, require_known
from game.entities.player import Player
from game.progression import progression_config
from game.progression.blessing_defs import BLESSING_DEFS
from game.progression.blessings import Blessings
from game.progression.level_up import LevelUpChoices
from game.progression.upgrade_defs import UPGRADE_DEFS, UpgradeDef
from game.progression.upgrades import Modifiers, apply_upgrade, at_hard_cap
from game.progression.xp import Experience, xp_to_next
from game.skills.reward import SkillReward
from game.skills.skill_defs import SKILL_DEFS, STARTING_SKILL, SkillDef
from game.skills.slots import SkillSlots
from game.world import wave_defs


@dataclass(frozen=True)
class Checkpoint:
    """Último jefe vencido: su nivel de juego. Se continúa en el siguiente."""

    boss_level: int

    def __post_init__(self) -> None:
        _require_int("punto de guardado", "boss_level", self.boss_level, minimum=1)

    @property
    def next_level(self) -> int:
        return self.boss_level + 1


def bosses_defeated(boss_level: int, every: int = wave_defs.BOSS_EVERY) -> int:
    """Jefes vencidos hasta el del nivel `boss_level` (0: ninguno): hay uno cada `every`."""
    return boss_level // every


@dataclass(frozen=True)
class RunProgress:
    """Lo que el jugador conserva: nivel, XP, mejoras elegidas, armas y habilidades.

    `pending_choices` son subidas de nivel que todavía no eligieron mejora,
    `skill_rewards` jefes vencidos que todavía no eligieron recompensa y
    `skill_level_ups` subidas de habilidad sin elegir (se ofrecen al continuar).
    `skills` es habilidad → nivel. `welcome_bosses` no es None si el guardado
    viene de antes de las habilidades y falta mostrar la bienvenida (jefes que
    había vencido). Los consumibles se suman cuando existan.
    """

    player_level: int = 1
    xp: int = 0
    upgrades: Mapping[str, int] = field(default_factory=dict)
    weapons: tuple[str, ...] = (combat_config.STARTING_WEAPON,)
    pending_choices: int = 0
    skills: Mapping[str, int] = field(default_factory=lambda: {STARTING_SKILL: 1})
    skill_rewards: int = 0
    skill_level_ups: int = 0
    welcome_bosses: int | None = None
    blessings: tuple[str, ...] = ()  # bendiciones del farol elegidas (se repiten)
    blessing_choices: int = 0  # bendiciones ganadas todavía sin elegir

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
        needed = xp_to_next(
            self.player_level, progression_config.XP_BASE, progression_config.XP_EXPONENT
        )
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
        _require_int(owner, "skill_level_ups", self.skill_level_ups, minimum=0)
        if self.welcome_bosses is not None:
            _require_int(owner, "welcome_bosses", self.welcome_bosses, minimum=0)
        validate_skills(owner, self.skills)
        for bid in self.blessings:
            require_known(owner, "bendición", bid, BLESSING_DEFS)
        _require_int(owner, "blessing_choices", self.blessing_choices, minimum=0)

    def __post_init__(self) -> None:
        self.validate()


def validate_skills(
    owner: str, skills: Mapping[str, int], skill_defs: Mapping[str, SkillDef] = SKILL_DEFS
) -> None:
    for sid, level in skills.items():
        require_known(owner, "habilidad", sid, skill_defs)
        _require_int(owner, f"skills.{sid}", level, minimum=1)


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


def snapshot(  # noqa: PLR0913, PLR0917 - cada parte de la partida que guarda el progreso
    experience: Experience,
    choices: LevelUpChoices,
    weapons: list[Weapon],
    skills: SkillSlots,
    reward: SkillReward,
    blessings: Blessings,
    welcome_bosses: int | None = None,
) -> RunProgress:
    """El progreso del jugador en este momento de la partida."""
    return RunProgress(
        player_level=experience.level,
        xp=experience.xp,
        upgrades=dict(choices.levels),
        weapons=tuple(w.id for w in weapons),
        pending_choices=choices.pending,
        skills=skills.levels,
        skill_rewards=reward.pending,
        skill_level_ups=reward.level_ups,
        welcome_bosses=welcome_bosses,
        blessings=tuple(blessings.owned),
        blessing_choices=blessings.pending,
    )


def restore(  # noqa: PLR0913, PLR0917 - cada parte de la partida que guarda el progreso
    progress: RunProgress,
    player: Player,
    experience: Experience,
    choices: LevelUpChoices,
    skills: SkillSlots,
    reward: SkillReward,
    blessings: Blessings,
) -> list[Weapon]:
    """Aplica el progreso a una partida recién creada y devuelve sus armas.

    Va después de las mejoras permanentes. Termina con vida llena y las
    habilidades listas para usar. Las bendiciones se vuelven a aplicar, como las mejoras.
    """
    experience.level, experience.xp = progress.player_level, progress.xp
    apply_upgrade_levels(progress.upgrades, player, choices.mods, choices.levels, choices.defs)
    choices.pending = progress.pending_choices
    skills.reset(progress.skills)
    reward.pending = progress.skill_rewards
    reward.level_ups = progress.skill_level_ups
    blessings.restore(progress.blessings, player, choices.mods)
    blessings.pending = progress.blessing_choices
    player.hp = player.max_hp
    return [create_weapon(wid) for wid in progress.weapons]
