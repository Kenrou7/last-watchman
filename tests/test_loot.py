import random

import pytest

from game.enemy_defs import ENEMY_DEFS, EnemyDef
from game.loot import Coin, roll_coins, scatter_coins
from game.render_menus import summary_lines
from game.state import GameState

# --- Probabilidades ---------------------------------------------------------------


@pytest.mark.parametrize("kind", list(ENEMY_DEFS))
def test_drop_rate_matches_data_with_fixed_seed(kind):
    d = ENEMY_DEFS[kind]
    rng = random.Random(1234)
    n = 20000
    drops = [roll_coins(d, rng) for _ in range(n)]
    rate = sum(1 for x in drops if x) / n
    assert rate == pytest.approx(d.coin_chance, abs=0.015)
    assert set(drops) <= {0, d.coins}


def test_same_seed_same_drops():
    d = ENEMY_DEFS["basic"]
    r1, r2 = random.Random(99), random.Random(99)
    assert [roll_coins(d, r1) for _ in range(200)] == [roll_coins(d, r2) for _ in range(200)]


def test_tanks_drop_more_than_basics_and_boss_always_drops_many():
    b, t, boss = ENEMY_DEFS["basic"], ENEMY_DEFS["tank"], ENEMY_DEFS["boss"]
    assert t.coin_chance * t.coins > b.coin_chance * b.coins
    assert boss.coin_chance == 1.0 and boss.coins >= 10


def test_invalid_chance_fails_fast():
    with pytest.raises(ValueError):
        EnemyDef(
            name="x",
            hp=1,
            speed=1,
            radius=1,
            damage=1,
            xp=1,
            sprite="skeleton",
            color=(0, 0, 0),
            coin_chance=1.5,
            coins=1,
        )


def test_scatter_keeps_amount():
    coins = scatter_coins(100, 100, 25, 56, 7)
    assert len(coins) == 25 and sum(c.value for c in coins) == 25
    assert scatter_coins(0, 0, 0, 10, 7) == []


# --- En la partida ---------------------------------------------------------------


def test_dead_boss_drops_coins_on_the_floor():
    s = GameState(seed=0)
    boss = s.spawn_enemy("boss")
    assert boss is not None
    boss.hp = 0
    s._update_combat(0)
    assert sum(c.value for c in s.coins) == ENEMY_DEFS["boss"].coins


def test_coins_are_collected_like_gems():
    s = GameState(seed=0)
    p = s.player
    s.coins = [Coin(p.x + 40, p.y, 1, 7), Coin(p.x + 2000, p.y, 1, 7)]
    for _ in range(30):
        s.update(1 / 60)
    assert s.run_coins == 1
    assert len(s.coins) == 1


def test_summary_has_the_run_stats():
    s = GameState(seed=0)
    s.elapsed, s.kills, s.run_coins = 125.7, 42, 9
    s.experience.level = 4
    s.game_level.level = 7
    assert s.summary() == {"time": 125.7, "level": 4, "game_level": 7, "kills": 42, "coins": 9}
    lines = summary_lines(s)
    assert "02:05" in lines[0]
    assert lines[1] == "Nivel de juego alcanzado: 7"
    assert lines[2] == "Nivel de jugador: 4"
    assert "42" in lines[3] and "9" in lines[4]


def test_total_accumulates_across_restarts():
    s = GameState(seed=0)
    for earned in (7, 5):
        s.run_coins = earned
        s.player.hp = 0
        s.update(1 / 60)
        assert s.game_over
        s.update(1 / 60)  # varios frames en game over no suman de nuevo
        s.restart()
        assert s.run_coins == 0
    assert s.total_coins == 12
