"""Habilidades del jugador: un espacio por habilidad, con su nivel y su recarga. Sin dibujado.

El espacio de cada habilidad es fijo: su lugar en SKILL_DEFS (tecla Q, W, E, R).
Las que todavía no se aprendieron dejan su espacio vacío.
"""

from collections.abc import Mapping

from game.skills.effects import SKILL_EFFECTS, SkillContext
from game.skills.skill_defs import (
    SKILL_DEFS,
    SKILL_LEVEL_EVERY,
    STARTING_SKILL,
    SkillDef,
    SkillParams,
    params_at,
)

SkillDefs = Mapping[str, SkillDef]


class Skill:
    """Una habilidad aprendida: su definición, su nivel y su recarga."""

    def __init__(self, skill_id: str, defs: SkillDefs = SKILL_DEFS, level: int = 1) -> None:
        if level < 1:
            raise ValueError(f"Nivel de habilidad inválido: {level}")
        self.id = skill_id
        self.d = defs[skill_id]
        self.level = level
        self.cooldown_left = 0.0

    @property
    def cooldown(self) -> float:
        return self.d.cooldown

    @property
    def params(self) -> SkillParams:
        return params_at(self.d, self.level)

    @property
    def ready(self) -> bool:
        return self.cooldown_left <= 0

    @property
    def charge(self) -> float:
        """0 recién usada, 1 lista (para el HUD)."""
        return 1.0 - min(1.0, self.cooldown_left / self.cooldown)

    def tick(self, dt: float) -> None:
        self.cooldown_left = max(0.0, self.cooldown_left - dt)

    def use(self, ctx: SkillContext) -> bool:
        """Usa la habilidad si está lista. False si está en recarga o no tuvo objetivo."""
        if not self.ready or not SKILL_EFFECTS[self.d.effect](self.params, ctx):
            return False
        self.cooldown_left = self.cooldown
        return True


class SkillSlots:
    """Los espacios de habilidad del jugador: uno por habilidad definida."""

    def __init__(self, defs: SkillDefs = SKILL_DEFS) -> None:
        self.defs = defs
        self.slots: list[Skill | None] = [None] * len(defs)

    @property
    def owned(self) -> list[str]:
        return [s.id for s in self.slots if s is not None]

    @property
    def levels(self) -> dict[str, int]:
        """Habilidad → nivel, en el orden de los espacios."""
        return {s.id: s.level for s in self.slots if s is not None}

    def slot_of(self, skill_id: str) -> int:
        return list(self.defs).index(skill_id)

    def skill(self, skill_id: str) -> Skill:
        s = self.slots[self.slot_of(skill_id)]
        if s is None:
            raise KeyError(f"No se tiene la habilidad {skill_id}")
        return s

    def learn(self, skill_id: str, level: int = 1) -> Skill:
        """Pone la habilidad en su espacio."""
        if skill_id in self.owned:
            raise ValueError(f"Ya se tiene la habilidad {skill_id}")
        new = Skill(skill_id, self.defs, level)
        self.slots[self.slot_of(skill_id)] = new
        return new

    def level_up(self, skill_id: str) -> None:
        self.skill(skill_id).level += 1

    def reset(self, levels: Mapping[str, int]) -> None:
        """Deja exactamente estas habilidades con estos niveles (al continuar)."""
        self.slots = [None] * len(self.defs)
        for sid, level in levels.items():
            self.learn(sid, level)

    def tick(self, dt: float) -> None:
        for s in self.slots:
            if s is not None:
                s.tick(dt)

    def use(self, slot: int, ctx: SkillContext) -> bool:
        """Usa la habilidad del espacio. False si está vacío, en recarga o sin objetivo."""
        s = self.slots[slot] if 0 <= slot < len(self.slots) else None
        return s is not None and s.use(ctx)


def starting_slots(defs: SkillDefs = SKILL_DEFS) -> SkillSlots:
    """Los espacios de una partida nueva: solo la habilidad inicial."""
    slots = SkillSlots(defs)
    slots.learn(STARTING_SKILL)
    return slots


def skill_level_ups(player_level: int, every: int = SKILL_LEVEL_EVERY) -> int:
    """Subidas de habilidad que da llegar a `player_level` (una cada `every` niveles)."""
    return player_level // every


def recalled_skills(bosses: int, player_level: int, defs: SkillDefs = SKILL_DEFS) -> dict[str, int]:
    """Las habilidades de un guardado de antes de que existieran: habilidad → nivel.

    La inicial más una por jefe vencido, hasta llenar los espacios. Los jefes que
    sobran y las subidas que correspondían al nivel de jugador se reparten como
    niveles, de a uno, empezando por la inicial.
    """
    order = [STARTING_SKILL, *(sid for sid in defs if sid != STARTING_SKILL)]
    owned = order[: min(len(order), 1 + bosses)]
    levels = dict.fromkeys(owned, 1)
    extra = max(0, 1 + bosses - len(order)) + skill_level_ups(player_level)
    for i in range(extra):
        levels[owned[i % len(owned)]] += 1
    return {sid: levels[sid] for sid in defs if sid in levels}
