"""Botín de los enemigos al morir: gemas de XP y monedas. Sin dibujado."""

import math
import random

from game.enemy import Enemy
from game.enemy_defs import EnemyDef
from game.pickups import Pickup
from game.xp import Gem


class Coin(Pickup):
    """Moneda en el piso. Se recoge igual que una gema; `value` = monedas que da."""

    __slots__ = ()


def roll_coins(enemy_def: EnemyDef, rng: random.Random) -> int:
    """Cuántas monedas suelta un enemigo de este tipo al morir (0 si no le tocó)."""
    if enemy_def.coin_chance > 0 and rng.random() < enemy_def.coin_chance:
        return enemy_def.coins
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


def drop_gems(enemy: Enemy, enemy_def: EnemyDef, radius: float) -> list[Gem]:
    """Gemas que suelta al morir: una de `xp`, o la lluvia en anillo del jefe."""
    n = enemy_def.death_gems
    if n == 0:
        return [Gem(enemy.x, enemy.y, enemy.xp, radius)] if enemy.xp > 0 else []
    gems = []
    for i in range(n):
        angle = 2 * math.pi * i / n
        dist = enemy.radius * (0.5 + (i % 3) * 0.4)
        x, y = enemy.x + math.cos(angle) * dist, enemy.y + math.sin(angle) * dist
        gems.append(Gem(x, y, enemy_def.death_gem_value, radius))
    return gems
