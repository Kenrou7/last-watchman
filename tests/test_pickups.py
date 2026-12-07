"""Gemas y monedas comparten el mecanismo de recolección."""

import pytest

from game.core.state import GameState
from game.entities import entity_config
from game.entities.loot import Coin
from game.entities.pickups import collect_pickups
from game.progression.xp import Gem


class Collector:
    def __init__(self, x: float, y: float, radius: float) -> None:
        self.x, self.y, self.radius = x, y, radius


@pytest.mark.parametrize("cls", [Gem, Coin])
def test_collect_merges_overflow_then_attracts_and_collects(cls):
    near = cls(110, 100, 2, 6)
    far = [cls(1000 + i, 1000, 1, 6) for i in range(3)]
    items, got = collect_pickups([*far, near], 3, Collector(100, 100, 16), 110, 480, 1 / 60)
    assert got == 2  # la cercana se recogió
    assert len(items) == 2  # la más vieja de las lejanas se fusionó
    assert sum(i.value for i in items) == 3
    assert all(isinstance(i, cls) for i in items)


def test_state_collects_gems_and_coins_the_same_way():
    s = GameState(seed=0)
    s.weapons = []
    p = s.player
    s.gems.append(Gem(p.x + 80, p.y, 1, entity_config.GEM_RADIUS))
    s.coins.append(Coin(p.x - 80, p.y, 1, entity_config.COIN_RADIUS))
    for _ in range(60):
        s.update(1 / 60)
    assert s.gems == [] and s.coins == []
    assert s.run_coins == 1 and s.experience.xp == 1
