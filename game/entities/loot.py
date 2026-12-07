"""Botín de los enemigos al morir: gemas de XP y monedas. Sin dibujado."""

import math
import random

from game.bosses.boss_defs import BossTierDef
from game.entities.affix_defs import EliteLootDef
from game.entities.enemy import Enemy
from game.entities.enemy_defs import EnemyDef
from game.entities.pickups import Pickup
from game.progression.xp import Gem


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
    """Gemas que suelta al morir: una de `xp`, o la lluvia en anillo si tiene `death_gems`."""
    n = enemy_def.death_gems
    if n == 0:
        return [Gem(enemy.x, enemy.y, enemy.xp, radius)] if enemy.xp > 0 else []
    return gem_rain(enemy, n, enemy_def.death_gem_value, radius)


def enemy_loot(
    enemy: Enemy, enemy_def: EnemyDef, rng: random.Random, gem_r: float, coin_r: float
) -> tuple[list[Gem], list[Coin]]:
    """Gemas y monedas que suelta un enemigo común al morir."""
    coins = scatter_coins(enemy.x, enemy.y, roll_coins(enemy_def, rng), enemy.radius, coin_r)
    return drop_gems(enemy, enemy_def, gem_r), coins


def elite_bonus(
    enemy: Enemy, loot: EliteLootDef, gem_r: float, coin_r: float
) -> tuple[list[Gem], list[Coin]]:
    """Botín extra de un élite, además del de su tipo: crece con la cantidad de afijos."""
    n = len(enemy.affixes)
    if n == 0:
        return [], []
    gems = gem_rain(enemy, n * loot.gems_per_affix, max(1, enemy.xp), gem_r)
    return gems, scatter_coins(enemy.x, enemy.y, n * loot.coins_per_affix, enemy.radius, coin_r)


def boss_loot(
    boss: Enemy, tier: BossTierDef, gem_r: float, coin_r: float
) -> tuple[list[Gem], list[Coin]]:
    """Botín del jefe según su categoría. (La habilidad llega con la carta de habilidades.)"""
    gems = gem_rain(boss, tier.death_gems, tier.death_gem_value, gem_r)
    return gems, scatter_coins(boss.x, boss.y, tier.coins, boss.radius, coin_r)


def gem_rain(enemy: Enemy, n: int, value: int, radius: float) -> list[Gem]:
    """`n` gemas de `value` en anillo alrededor del enemigo (élites y jefes)."""
    gems = []
    for i in range(n):
        angle = 2 * math.pi * i / n
        dist = enemy.radius * (0.5 + (i % 3) * 0.4)
        x, y = enemy.x + math.cos(angle) * dist, enemy.y + math.sin(angle) * dist
        gems.append(Gem(x, y, value, radius))
    return gems
