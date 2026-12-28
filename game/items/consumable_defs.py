"""Consumables y sus drops (datos de balance).

Cada consumible tiene un máximo que se puede acumular y un `effect` que elige la función
que lo ejecuta (game/items/consumable_effects.py → CONSUMABLE_EFFECTS, que valida que
exista). Sus números van en `params`, una dataclass propia de cada efecto. Para agregar
uno: una entrada en CONSUMABLE_DEFS (con su peso en DROP), sus textos `item.<id>.name` y
su ícono (game/render/art/consumables.py); si el efecto es nuevo, sus params y una
función más en CONSUMABLE_EFFECTS. Orden de la lista = orden de Tab.
"""

from collections.abc import Mapping
from dataclasses import dataclass

from game.core.validation import (
    require,
    require_known,
    require_positive,
    require_probability,
)
from game.i18n import require_keys


@dataclass(frozen=True)
class FlareParams:
    """Bengala: quema y ralentiza a los enemigos en un radio grande alrededor del jugador."""

    damage: float
    radius: float
    slow_factor: float  # fracción de la velocidad que conservan (0.5 = la mitad)
    slow_time: float  # s ralentizados

    def __post_init__(self) -> None:
        owner = "bengala"
        require_positive(owner, damage=self.damage, radius=self.radius, slow_time=self.slow_time)
        require(0 < self.slow_factor < 1, owner, f"slow_factor fuera de (0, 1): {self.slow_factor}")


@dataclass(frozen=True)
class HolyWaterParams:
    """Agua bendita: charco que daña con el tiempo a los enemigos que lo pisan."""

    dps: float  # daño por segundo
    radius: float
    duration: float  # s que dura el charco
    tick: float  # s entre golpes

    def __post_init__(self) -> None:
        require_positive(
            "agua bendita",
            dps=self.dps,
            radius=self.radius,
            duration=self.duration,
            tick=self.tick,
        )


@dataclass(frozen=True)
class OilParams:
    """Frasco de aceite: granada de mano, explosión chica e inmediata sobre el más cercano."""

    damage: float
    radius: float
    range: float  # px: distancia máxima al objetivo

    def __post_init__(self) -> None:
        require_positive(
            "frasco de aceite", damage=self.damage, radius=self.radius, range=self.range
        )


@dataclass(frozen=True)
class TonicParams:
    """Tónico: cura una parte de la vida máxima."""

    heal_fraction: float

    def __post_init__(self) -> None:
        f = self.heal_fraction
        require(0 < f <= 1, "tónico", f"heal_fraction fuera de (0, 1]: {f}")


ConsumableParams = FlareParams | HolyWaterParams | OilParams | TonicParams


@dataclass(frozen=True)
class ConsumableDef:
    """El nombre está en game/i18n: `item.<id>.name`."""

    effect: str
    max_stack: int  # cuántos se acumulan como máximo
    params: ConsumableParams

    def __post_init__(self) -> None:
        require_positive(f"consumible de {self.effect!r}", max_stack=self.max_stack)


@dataclass(frozen=True)
class DropDef:
    """Cuándo suelta un consumible un enemigo al morir y cuál (por peso)."""

    common_chance: float  # probabilidad de un enemigo común
    elite_chance: float  # probabilidad de un élite (con afijos)
    weights: Mapping[str, float]  # id de consumible → peso relativo

    def __post_init__(self) -> None:
        owner = "drops de consumibles"
        require_probability(owner, "common_chance", self.common_chance)
        require_probability(owner, "elite_chance", self.elite_chance)
        require(bool(self.weights), owner, "weights no puede estar vacío")
        for kind, w in self.weights.items():
            require(w > 0, owner, f"peso de {kind!r} debe ser > 0 (es {w})")


CONSUMABLE_DEFS: dict[str, ConsumableDef] = {
    "flare": ConsumableDef(
        effect="flare",
        max_stack=3,
        params=FlareParams(damage=15, radius=320.0, slow_factor=0.5, slow_time=4.0),
    ),
    "holy_water": ConsumableDef(
        effect="holy_water",
        max_stack=3,
        params=HolyWaterParams(dps=25, radius=110.0, duration=6.0, tick=0.5),
    ),
    "oil": ConsumableDef(
        effect="oil",
        max_stack=5,
        params=OilParams(damage=60, radius=90.0, range=450.0),
    ),
    "tonic": ConsumableDef(effect="tonic", max_stack=3, params=TonicParams(heal_fraction=0.35)),
}

DROP = DropDef(
    common_chance=0.01,
    elite_chance=0.3,
    weights={"flare": 1.0, "holy_water": 1.0, "oil": 2.0, "tonic": 1.0},
)


def validate_drop(drop: DropDef, defs: Mapping[str, ConsumableDef]) -> None:
    """Cada peso del drop es de un consumible que existe."""
    for kind in drop.weights:
        require_known("drops de consumibles", "consumible", kind, defs)


validate_drop(DROP, CONSUMABLE_DEFS)
for _kind in CONSUMABLE_DEFS:
    require_keys(f"consumible {_kind!r}", (f"item.{_kind}.name",))
