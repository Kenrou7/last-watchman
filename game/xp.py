"""Experiencia, niveles y gemas. Sin dibujado."""

import logging
import math
from collections.abc import Callable
from typing import TypeVar

log = logging.getLogger(__name__)


def xp_to_next(level: int, base: float, exponent: float) -> int:
    """XP necesaria para pasar de `level` a `level + 1`."""
    if level < 1:
        raise ValueError(f"nivel inválido: {level}")
    return max(1, round(base * level**exponent))


class Experience:
    def __init__(self, base: float, exponent: float):
        self.base = base
        self.exponent = exponent
        self.level = 1
        self.xp = 0  # XP acumulada dentro del nivel actual
        self.on_level_up: list[Callable[[int], None]] = []

    @property
    def needed(self) -> int:
        return xp_to_next(self.level, self.base, self.exponent)

    @property
    def progress(self) -> float:
        return self.xp / self.needed

    def add(self, amount: int) -> int:
        """Suma XP; dispara on_level_up por cada nivel subido. Devuelve cuántos subió."""
        if amount < 0:
            raise ValueError(f"XP negativa: {amount}")
        self.xp += amount
        gained = 0
        while self.xp >= self.needed:
            self.xp -= self.needed
            self.level += 1
            gained += 1
            for listener in self.on_level_up:
                listener(self.level)
        return gained


class Gem:
    __slots__ = ("x", "y", "value", "radius")

    def __init__(self, x: float, y: float, value: int, radius: float):
        self.x = x
        self.y = y
        self.value = value
        self.radius = radius


# Gemas y monedas (subclase de Gem) se atraen y fusionan igual; el tipo se conserva.
G = TypeVar("G", bound=Gem)


def update_gems(  # noqa: PLR0913, PLR0917 - posición, radios y velocidad del recolector
    gems: list[G],
    px: float,
    py: float,
    player_radius: float,
    pickup_radius: float,
    speed: float,
    dt: float,
) -> tuple[list[G], int]:
    """Atrae las gemas cercanas y recoge las que tocan al jugador.

    Devuelve (gemas que quedan, XP recogida).
    """
    remaining: list[G] = []
    collected = 0
    pr2 = pickup_radius * pickup_radius
    for g in gems:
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


def merge_gems(gems: list[G], max_gems: int) -> list[G]:
    """Si hay más de `max_gems`, fusiona las más viejas con su vecina más cercana.

    La XP total se conserva. Las gemas nuevas van al final de la lista, así
    que las primeras son las más viejas (normalmente lejos del jugador).
    """
    if max_gems < 1:
        raise ValueError(f"max_gems debe ser >= 1: {max_gems}")
    while len(gems) > max_gems:
        oldest = gems.pop(0)
        nearest = min(gems, key=lambda g: (g.x - oldest.x) ** 2 + (g.y - oldest.y) ** 2)
        nearest.value += oldest.value
    return gems


def log_level_up(level: int) -> None:
    log.info("Subió al nivel %d", level)
