"""Habilidades equipadas: espacios (Q y E), recarga y mejoras de habilidad. Sin dibujado.

Cada habilidad equipada guarda sus propios niveles de mejora: si se reemplaza,
sus mejoras se van con ella. Las mejoras de las habilidades que se tienen
entran al pool de mejoras al subir de nivel (game/level_up.py).
"""

from collections.abc import Mapping
from dataclasses import fields, replace

from game import config
from game.skill_defs import (
    SKILL_DEFS,
    SKILL_UPGRADE_DEFS,
    SkillDef,
    SkillParams,
    SkillUpgradeDef,
    stat_value,
)
from game.skill_effects import SKILL_EFFECTS, SkillContext
from game.upgrades import CardText

SkillDefs = Mapping[str, SkillDef]
SkillUpgradeDefs = Mapping[str, SkillUpgradeDef]


class Skill:
    """Una habilidad equipada: su definición, sus niveles de mejora y su recarga."""

    def __init__(
        self,
        skill_id: str,
        defs: SkillDefs = SKILL_DEFS,
        upgrades: SkillUpgradeDefs = SKILL_UPGRADE_DEFS,
    ) -> None:
        self.id = skill_id
        self.d = defs[skill_id]
        self.upgrades = upgrades
        self.levels: dict[str, int] = {}
        self.cooldown_left = 0.0

    def stat(self, name: str) -> float:
        """El valor de `name` con las mejoras elegidas."""
        bonus = sum(
            self.upgrades[uid].value * level
            for uid, level in self.levels.items()
            if self.upgrades[uid].stat == name
        )
        return stat_value(self.d, name) + bonus

    @property
    def cooldown(self) -> float:
        return self.stat("cooldown")

    @property
    def params(self) -> SkillParams:
        """Los params de la definición con las mejoras sumadas (enteros siguen enteros)."""
        types = {f.name: f.type for f in fields(self.d.params)}
        changed = {self.upgrades[uid].stat for uid in self.levels} - {"cooldown"}
        values: dict[str, float] = {}
        for name in changed:
            v = self.stat(name)
            values[name] = round(v) if types[name] is int else v
        return replace(self.d.params, **values)  # type: ignore[arg-type]  # campos de la unión: los valida validate_skill_upgrades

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

    def upgrade_options(self) -> list[str]:
        return [
            uid
            for uid, u in self.upgrades.items()
            if u.skill == self.id and self.levels.get(uid, 0) < u.max_level
        ]


class SkillSlots:
    """Los espacios de habilidad del jugador (uno por tecla)."""

    def __init__(
        self,
        size: int = config.SKILL_SLOTS,
        defs: SkillDefs = SKILL_DEFS,
        upgrades: SkillUpgradeDefs = SKILL_UPGRADE_DEFS,
    ) -> None:
        self.defs = defs
        self.upgrades = upgrades
        self.slots: list[Skill | None] = [None] * size

    @property
    def owned(self) -> list[str]:
        return [s.id for s in self.slots if s is not None]

    def skill(self, skill_id: str) -> Skill:
        return next(s for s in self.slots if s is not None and s.id == skill_id)

    def free_slot(self) -> int | None:
        return next((i for i, s in enumerate(self.slots) if s is None), None)

    def equip(self, skill_id: str, slot: int) -> Skill:
        """Pone la habilidad en el espacio (reemplaza la que hubiera, con sus mejoras)."""
        if skill_id in self.owned:
            raise ValueError(f"Ya se tiene la habilidad {skill_id}")
        new = Skill(skill_id, self.defs, self.upgrades)
        self.slots[slot] = new
        return new

    def tick(self, dt: float) -> None:
        for s in self.slots:
            if s is not None:
                s.tick(dt)

    def use(self, slot: int, ctx: SkillContext) -> bool:
        """Usa la habilidad del espacio. False si está vacío, en recarga o sin objetivo."""
        s = self.slots[slot] if 0 <= slot < len(self.slots) else None
        return s is not None and s.use(ctx)

    # --- Mejoras de habilidad (las ofrece game/level_up.py) ---------------------

    def upgrade_options(self) -> list[str]:
        """Mejoras de las habilidades equipadas que no llegaron a su tope."""
        return [uid for s in self.slots if s is not None for uid in s.upgrade_options()]

    def handles(self, uid: str) -> bool:
        return uid in self.upgrades

    def apply_upgrade(self, uid: str) -> None:
        u = self.upgrades[uid]
        s = self.skill(u.skill)
        level = s.levels.get(uid, 0)
        if level >= u.max_level:
            raise ValueError(f"La mejora {uid} ya está en su tope")
        s.levels[uid] = level + 1

    def card(self, uid: str) -> CardText:
        u = self.upgrades[uid]
        nxt = self.skill(u.skill).levels.get(uid, 0) + 1
        return CardText(
            u.name, u.description.format(value=u.value), f"Nivel {nxt} de {u.max_level}"
        )
