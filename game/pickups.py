"""Recogibles: cosas en el piso que el jugador atrae y junta (gemas, monedas…).

Todos comparten el mismo mecanismo: si hay demasiados se fusionan los más
viejos, los que están dentro del radio de recolección se acercan al jugador y
los que lo tocan se recogen sumando su `value`. Sin dibujado.
"""

import math
from typing import Protocol, TypeVar


class Pickup:
    __slots__ = ("x", "y", "value", "radius")

    def __init__(self, x: float, y: float, value: int, radius: float):
        self.x = x
        self.y = y
        self.value = value
        self.radius = radius


class Collector(Protocol):
    """Lo que junta recogibles: posición y radio (el jugador)."""

    x: float
    y: float
    radius: float


# Las funciones conservan el tipo concreto (Gem, Coin…) de la lista que reciben.
P = TypeVar("P", bound=Pickup)


def attract_and_collect(  # noqa: PLR0913, PLR0917 - posición, radios y velocidad del recolector
    items: list[P],
    px: float,
    py: float,
    player_radius: float,
    pickup_radius: float,
    speed: float,
    dt: float,
) -> tuple[list[P], int]:
    """Atrae los recogibles cercanos y junta los que tocan al jugador.

    Devuelve (los que quedan, suma de `value` recogida).
    """
    remaining: list[P] = []
    collected = 0
    pr2 = pickup_radius * pickup_radius
    for g in items:
        dx, dy = px - g.x, py - g.y
        d2 = dx * dx + dy * dy
        if d2 <= pr2:
            d = math.sqrt(d2)
            step = speed * dt
            if d <= step + player_radius + g.radius:
                collected += g.value
                continue
            g.x += dx / d * step
            g.y += dy / d * step
        remaining.append(g)
    return remaining, collected


def merge_overflow(items: list[P], max_items: int) -> list[P]:
    """Si hay más de `max_items`, fusiona los más viejos con su vecino más cercano.

    El `value` total se conserva. Los nuevos van al final de la lista, así que
    los primeros son los más viejos (normalmente lejos del jugador).
    """
    if max_items < 1:
        raise ValueError(f"max_items debe ser >= 1: {max_items}")
    while len(items) > max_items:
        oldest = items.pop(0)
        nearest = min(items, key=lambda g: (g.x - oldest.x) ** 2 + (g.y - oldest.y) ** 2)
        nearest.value += oldest.value
    return items


def collect_pickups(
    items: list[P],
    max_items: int,
    collector: Collector,
    pickup_radius: float,
    speed: float,
    dt: float,
) -> tuple[list[P], int]:
    """Un frame de recogibles: fusiona el exceso, atrae y junta."""
    items = merge_overflow(items, max_items)
    return attract_and_collect(
        items, collector.x, collector.y, collector.radius, pickup_radius, speed, dt
    )
