"""Cofres en el mapa: cuándo y dónde aparecen y qué dan al abrirse. Sin dibujado.

Aparecen cada tanto lejos del jugador, fuera de los muros, hasta un tope. Se abren al
tocarlos. La recompensa se sortea por pesos (game/items/chest_defs.py): consumibles
sueltos alrededor, monedas o una habilidad (se elige desde la pausa, como la del jefe).
"""

import math
import random
from collections.abc import Sequence
from dataclasses import dataclass, field

from game.entities.loot import Coin, scatter_coins
from game.items import items_config
from game.items.chest_defs import (
    CHESTS,
    REWARD_COINS,
    REWARD_CONSUMABLES,
    REWARD_SKILL,
    ChestDef,
)
from game.items.consumable_defs import DROP, DropDef
from game.items.drops import ConsumablePickup, pick_kind
from game.world.obstacles import ObstacleMap


@dataclass
class Chest:
    x: float
    y: float
    radius: float


@dataclass
class ChestLoot:
    """Lo que dio un cofre al abrirse."""

    items: list[ConsumablePickup] = field(default_factory=list)
    coins: list[Coin] = field(default_factory=list)
    skill: bool = False  # una recompensa de habilidad para elegir desde la pausa


def find_spot(  # noqa: PLR0913, PLR0917 - jugador, mapa, obstáculos, datos y sorteo
    player: tuple[float, float],
    obstacles: ObstacleMap,
    rng: random.Random,
    chest: ChestDef = CHESTS,
    tries: int = items_config.CHEST_SPAWN_TRIES,
) -> tuple[float, float] | None:
    """Un lugar libre dentro del mapa y lejos del jugador (None si no lo encuentra en `tries`)."""
    margin = chest.radius + items_config.CHEST_EDGE_MARGIN
    clearance = chest.radius + items_config.CHEST_WALL_CLEARANCE
    for _ in range(tries):
        x = rng.uniform(margin, obstacles.map_w - margin)
        y = rng.uniform(margin, obstacles.map_h - margin)
        if math.hypot(x - player[0], y - player[1]) < chest.min_player_distance:
            continue
        if not obstacles.overlaps(x, y, clearance):
            return x, y
    return None


class ChestSpawner:
    """Cuenta el intervalo y hace aparecer cofres. El tiempo solo corre con lugar en el mapa."""

    def __init__(self, chest: ChestDef = CHESTS) -> None:
        self.chest = chest
        self.timer = 0.0

    def update(  # noqa: PLR0913, PLR0917 - tiempo, cofres, jugador, obstáculos y sorteo
        self,
        dt: float,
        chests: list[Chest],
        player: tuple[float, float],
        obstacles: ObstacleMap,
        rng: random.Random,
    ) -> Chest | None:
        """Suma `dt`; cumplido el intervalo, intenta poner un cofre (si no hay lugar, reintenta
        en el próximo frame sin perder lo acumulado)."""
        if len(chests) >= self.chest.max_chests:
            self.timer = 0.0
            return None
        self.timer = min(self.timer + dt, self.chest.interval)
        if self.timer < self.chest.interval:
            return None
        spot = find_spot(player, obstacles, rng, self.chest)
        if spot is None:
            return None
        self.timer = 0.0
        new = Chest(spot[0], spot[1], self.chest.radius)
        chests.append(new)
        return new


def touched(chests: Sequence[Chest], x: float, y: float, radius: float) -> list[Chest]:
    """Los cofres que toca un cuerpo en (x, y) con ese radio."""
    return [c for c in chests if math.hypot(c.x - x, c.y - y) <= c.radius + radius]


def roll_reward(rng: random.Random, chest: ChestDef = CHESTS) -> str:
    """Qué da un cofre: "consumables", "coins" o "skill", por peso."""
    return pick_kind(rng, chest.rewards)


def _ring(x: float, y: float, i: int, n: int) -> tuple[float, float]:
    angle = 2 * math.pi * i / n
    return x + math.cos(angle) * items_config.CHEST_SCATTER, y + math.sin(
        angle
    ) * items_config.CHEST_SCATTER


def open_chest(  # noqa: PLR0913, PLR0917 - cofre, sorteo, datos y radios
    chest: Chest,
    rng: random.Random,
    coin_radius: float,
    chest_def: ChestDef = CHESTS,
    drop: DropDef = DROP,
) -> ChestLoot:
    """Sortea la recompensa y la arma alrededor del cofre."""
    reward = roll_reward(rng, chest_def)
    if reward == REWARD_SKILL:
        return ChestLoot(skill=True)
    if reward == REWARD_COINS:
        coins = scatter_coins(
            chest.x, chest.y, chest_def.coins, items_config.CHEST_SCATTER, coin_radius
        )
        return ChestLoot(coins=coins)
    assert reward == REWARD_CONSUMABLES  # los tipos los valida ChestDef
    n = chest_def.consumables_count
    items = [
        ConsumablePickup(
            *_ring(chest.x, chest.y, i, n),
            1,
            items_config.ITEM_RADIUS,
            pick_kind(rng, drop.weights),
        )
        for i in range(n)
    ]
    return ChestLoot(items=items)
