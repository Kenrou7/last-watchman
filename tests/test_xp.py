import logging
import random

import pytest

from game.core.state import GameState
from game.entities.enemy import Enemy
from game.entities.pickups import attract_and_collect, merge_overflow
from game.progression import progression_config
from game.progression.xp import Experience, Gem, xp_to_next
from game.world.obstacles import empty_map

# --- Curva y niveles ------------------------------------------------------------


def test_curve_matches_formula_and_grows():
    for lvl in range(1, 30):
        assert xp_to_next(lvl, 5, 1.2) == round(5 * lvl**1.2)
        assert xp_to_next(lvl + 1, 5, 1.2) >= xp_to_next(lvl, 5, 1.2)


def test_xp_accumulates_and_levels_follow_curve():
    xp = Experience(5, 1.2)
    total = 0
    for _ in range(1000):
        xp.add(1)
        total += 1
    # Reconstruir el nivel esperado desde la curva
    lvl, rest = 1, total
    while rest >= xp_to_next(lvl, 5, 1.2):
        rest -= xp_to_next(lvl, 5, 1.2)
        lvl += 1
    assert (xp.level, xp.xp) == (lvl, rest)


def test_multiple_level_ups_fire_event_each_time():
    xp = Experience(5, 1.2)
    seen: list[int] = []
    xp.on_level_up.append(seen.append)
    gained = xp.add(xp_to_next(1, 5, 1.2) + xp_to_next(2, 5, 1.2) + 1)
    assert gained == 2
    assert seen == [2, 3]
    assert xp.xp == 1


def test_negative_xp_fails_fast():
    with pytest.raises(ValueError):
        Experience(5, 1.2).add(-1)


# --- Gemas --------------------------------------------------------------------


def test_every_dead_enemy_drops_a_gem():
    s = GameState(seed=0)
    s.set_obstacles(empty_map(s.map_w, s.map_h))  # posiciones exactas: sin muros que las corran
    s.gems.clear()
    for i in range(5):
        e = Enemy(500 + i * 40, 500, 0, 14, 10, hp=10)
        e.hp = 0
        s.enemies.append(e)
    s._update_combat(0.0)
    assert len(s.gems) == 5
    assert s.kills == 5
    assert {(g.x, g.y) for g in s.gems} == {(500 + i * 40, 500) for i in range(5)}


def test_gems_attract_only_inside_radius_and_get_collected():
    near = Gem(100 + 80, 100, 1, 6)
    far = Gem(100 + 300, 100, 1, 6)
    gems, xp = attract_and_collect([near, far], 100, 100, 16, 110, 480, 0.05)
    assert xp == 0
    assert near.x < 180  # se acercó
    assert far.x == 400  # no se movió
    for _ in range(10):
        gems, got = attract_and_collect(gems, 100, 100, 16, 110, 480, 0.05)
        xp += got
    assert xp == 1 and gems == [far]


def test_state_collects_gem_and_levels_up_with_log(caplog):
    s = GameState(seed=0)
    p = s.player
    s.gems.append(
        Gem(
            p.x + 30,
            p.y,
            xp_to_next(1, progression_config.XP_BASE, progression_config.XP_EXPONENT),
            6,
        )
    )
    with caplog.at_level(logging.INFO, logger="game.progression.xp"):
        s.update(1 / 60)
    assert s.experience.level == 2
    assert "nivel 2" in caplog.text


def test_merge_keeps_total_xp_and_respects_cap():
    rng = random.Random(3)
    gems = [
        Gem(rng.uniform(0, 4000), rng.uniform(0, 4000), rng.randint(1, 3), 6) for _ in range(500)
    ]
    total = sum(g.value for g in gems)
    merged = merge_overflow(gems, 150)
    assert len(merged) == 150
    assert sum(g.value for g in merged) == total


def test_merge_noop_under_cap():
    gems = [Gem(0, 0, 1, 6), Gem(5, 5, 1, 6)]
    assert merge_overflow(gems, 150) == gems


def test_xp_to_next_rejects_level_below_one():
    with pytest.raises(ValueError):
        xp_to_next(0, progression_config.XP_BASE, progression_config.XP_EXPONENT)


def test_merge_overflow_rejects_non_positive_max():
    with pytest.raises(ValueError):
        merge_overflow([Gem(0, 0, 1, 6)], 0)
