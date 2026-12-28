"""Consumibles en el piso: sorteo del drop y recolección. Sin dibujado.

Usan el mecanismo de recogibles (game/entities/pickups.py). Un tipo con el inventario
lleno no se atrae ni se junta (queda en el piso para después) y no frena a los demás.
"""

import random
from collections.abc import Mapping

from game.entities.pickups import Collector, Pickup, attract_and_collect, merge_overflow
from game.items import items_config
from game.items.consumable_defs import DROP, DropDef
from game.items.inventory import Inventory


class ConsumablePickup(Pickup):
    """Consumible en el piso; `value` = cuántos da (más de uno si se fusionaron)."""

    __slots__ = ("kind",)

    def __init__(self, x: float, y: float, value: int, radius: float, kind: str):
        super().__init__(x, y, value, radius)
        self.kind = kind


def pick_kind(rng: random.Random, weights: Mapping[str, float]) -> str:
    """Un tipo al azar según sus pesos."""
    return rng.choices(list(weights), weights=list(weights.values()))[0]


def roll_consumable(is_elite: bool, rng: random.Random, drop: DropDef = DROP) -> str | None:
    """Qué consumible suelta un enemigo al morir (None si no le tocó)."""
    chance = drop.elite_chance if is_elite else drop.common_chance
    if rng.random() >= chance:
        return None
    return pick_kind(rng, drop.weights)


def collect_consumables(  # noqa: PLR0913, PLR0917 - lista, inventario y datos del recolector
    items: list[ConsumablePickup],
    inventory: Inventory,
    collector: Collector,
    pickup_radius: float,
    speed: float,
    dt: float,
) -> list[ConsumablePickup]:
    """Un frame: fusiona el exceso por tipo, atrae y suma al inventario.

    Lo que no entra en el inventario vuelve al piso, en la posición del jugador.
    """
    out: list[ConsumablePickup] = []
    for kind in inventory.kinds:
        group = [i for i in items if i.kind == kind]
        if not group:
            continue
        group = merge_overflow(group, items_config.MAX_FLOOR_PER_KIND)
        if not inventory.full(kind):
            group, got = attract_and_collect(
                group, collector.x, collector.y, collector.radius, pickup_radius, speed, dt
            )
            left = inventory.add(kind, got) if got else 0
            if left:
                radius = items_config.ITEM_RADIUS
                group.append(ConsumablePickup(collector.x, collector.y, left, radius, kind))
        out.extend(group)
    return out
