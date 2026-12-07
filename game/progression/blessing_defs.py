"""Bendiciones del farol (datos de balance): se elige 1 de `BLESSING_CHOICES` cada
`story_defs.STORY.blessing_every` niveles de jefe y duran toda la partida.

`effect` es uno de game/progression/upgrades.py → EFFECTS (el mismo que usan las mejoras) o
`damage_taken` (fracción menos de daño recibido); game/progression/blessings.py lo valida.
La misma bendición se puede volver a elegir: se acumula.

Nombre y descripción en game/i18n (`blessing.<id>.name` y `.desc`). La
descripción es un formato con `{percent}` (el valor en %) y `{value}`.
"""

from dataclasses import dataclass

from game.core.validation import require_positive

BLESSING_CHOICES = 3


@dataclass(frozen=True)
class BlessingDef:
    effect: str
    value: float

    def __post_init__(self) -> None:
        require_positive(f"bendición de {self.effect!r}", value=self.value)

    @property
    def percent(self) -> int:
        return round(self.value * 100)


BLESSING_DEFS: dict[str, BlessingDef] = {
    "steady_flame": BlessingDef("damage_taken", 0.15),
    "noon_glow": BlessingDef("damage_mult", 0.20),
    "quick_hours": BlessingDef("fire_rate_mult", 0.15),
    "night_round": BlessingDef("move_speed_mult", 0.10),
    "long_vigil": BlessingDef("regen", 1.0),
    "calling_light": BlessingDef("pickup_mult", 0.40),
}
