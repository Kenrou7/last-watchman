"""Botín de los enemigos: monedas. Sin dibujado."""

import math
import random

from game.xp import Gem


class Coin(Gem):
    """Moneda en el piso. Se recoge igual que una gema; `value` = monedas que da."""

    __slots__ = ()


def roll_coins(enemy_def: dict, rng: random.Random) -> int:
    """Cuántas monedas suelta un enemigo de este tipo al morir (0 si no le tocó)."""
    chance = enemy_def.get("coin_chance", 0.0)
    if not 0.0 <= chance <= 1.0:
        raise ValueError(f"coin_chance fuera de rango: {chance}")
    if chance > 0 and rng.random() < chance:
        return enemy_def["coins"]
    return 0


def scatter_coins(x: float, y: float, amount: int, spread: float, radius: float) -> list[Coin]:
    """`amount` monedas de valor 1 repartidas en anillo alrededor de (x, y)."""
    if amount <= 1:
        return [Coin(x, y, 1, radius)] if amount == 1 else []
    coins = []
    for i in range(amount):
        angle = 2 * math.pi * i / amount
        dist = spread * (0.4 + 0.6 * ((i * 7) % amount) / amount)
        coins.append(Coin(x + math.cos(angle) * dist, y + math.sin(angle) * dist, 1, radius))
    return coins
