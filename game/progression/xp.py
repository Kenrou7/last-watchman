"""Experiencia, niveles y gemas. Sin dibujado."""

import logging
from collections.abc import Callable

from game.entities.pickups import Pickup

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


class Gem(Pickup):
    """Gema de experiencia en el piso; `value` = XP que da."""

    __slots__ = ()


def log_level_up(level: int) -> None:
    log.info("Subió al nivel %d", level)
