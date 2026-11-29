import random
from collections import Counter

import pytest

from game import config, wave_defs
from game.enemy import Enemy, separate
from game.enemy_defs import ENEMY_DEFS
from game.state import GameState
from game.waves import pick_enemy_kind, wave_at

WAVES = wave_defs.WAVES


def run(state, seconds, dt=1 / 60):
    for _ in range(int(round(seconds / dt))):
        state.update(dt)


def invincible_pacifist(seed=0):
    s = GameState(seed=seed)
    s.player.hp = s.player.max_hp = 10**9
    s.weapons = []
    return s


# --- Tabla de oleadas ----------------------------------------------------------


@pytest.mark.parametrize("i", range(len(WAVES)))
def test_wave_table_applies_by_time(i):
    row = WAVES[i]
    for t in (
        row["start"],
        row["start"] + 0.5,
        (WAVES[i + 1]["start"] - 0.01) if i + 1 < len(WAVES) else row["start"] + 59,
    ):
        w = wave_at(t)
        assert w["spawn_interval"] == row["spawn_interval"]
        assert w["hp_mult"] == row["hp_mult"]
        assert w["weights"] == row["weights"]


def test_endless_keeps_scaling_after_last_row():
    last = WAVES[-1]
    w1 = wave_at(last["start"] + wave_defs.ENDLESS_STEP)
    w5 = wave_at(last["start"] + 5 * wave_defs.ENDLESS_STEP)
    assert w1["spawn_interval"] < last["spawn_interval"]
    assert w5["spawn_interval"] < w1["spawn_interval"]
    assert w5["hp_mult"] > w1["hp_mult"] > last["hp_mult"]
    assert wave_at(10**6)["spawn_interval"] == wave_defs.MIN_SPAWN_INTERVAL


def test_table_is_sorted_and_references_known_enemies():
    starts = [r["start"] for r in WAVES]
    assert starts == sorted(starts) and starts[0] == 0
    for r in WAVES:
        assert set(r["weights"]) <= set(ENEMY_DEFS)


def test_state_uses_wave_for_spawn_interval_and_hp():
    s = invincible_pacifist()
    s.elapsed = WAVES[2]["start"] + 1
    s.update(1 / 60)
    assert s.spawner.interval == WAVES[2]["spawn_interval"]
    e = s.spawn_enemy("basic")
    assert e.max_hp == pytest.approx(ENEMY_DEFS["basic"]["hp"] * WAVES[2]["hp_mult"])


def test_pick_kind_follows_weights():
    rng = random.Random(0)
    c = Counter(pick_enemy_kind({"basic": 3, "fast": 1}, rng) for _ in range(4000))
    assert set(c) == {"basic", "fast"}
    assert 2.5 < c["basic"] / c["fast"] < 3.5


# --- Tipos ----------------------------------------------------------------------


@pytest.mark.parametrize("kind", ["basic", "fast", "tank"])
def test_spawned_enemy_has_its_type_attributes(kind):
    s = GameState(seed=0)
    e = s.spawn_enemy(kind)
    assert e is not None
    d = ENEMY_DEFS[kind]
    assert (e.kind, e.speed, e.radius, e.damage, e.max_hp, e.xp) == (
        kind,
        d["speed"],
        d["radius"],
        d["damage"],
        d["hp"],
        d["xp"],
    )


def test_type_roles():
    b, f, t = ENEMY_DEFS["basic"], ENEMY_DEFS["fast"], ENEMY_DEFS["tank"]
    assert f["hp"] < b["hp"] and f["speed"] > b["speed"]
    assert t["hp"] > b["hp"] and t["speed"] < b["speed"] and t["damage"] > b["damage"]


def test_all_three_types_appear_over_a_run():
    s = invincible_pacifist(seed=4)
    seen: set[str] = set()
    for _ in range(int(200 * 60 / 6)):
        run(s, 0.1)
        seen.update(e.kind for e in s.enemies)
        s.enemies = s.enemies[-50:]  # que no tope en MAX_ENEMIES
    assert {"basic", "fast", "tank"} <= seen


def test_dead_enemy_drops_gem_worth_its_xp():
    s = GameState(seed=0)
    e = s.spawn_enemy("tank")
    assert e is not None
    e.hp = 0
    s._update_combat(0)
    assert [g.value for g in s.gems] == [ENEMY_DEFS["tank"]["xp"]]


# --- Jefe ---------------------------------------------------------------------


def test_boss_spawns_once_at_five_minutes():
    s = invincible_pacifist()
    s.elapsed = wave_defs.BOSS_TIME - 0.5
    run(s, 0.4)
    assert s.boss is None
    run(s, 0.2)
    assert s.boss is not None and s.boss.kind == "boss"
    boss = s.boss
    run(s, 2)
    assert sum(1 for e in s.enemies if e.kind == "boss") == 1
    s.enemies.remove(boss)  # aunque desaparezca, no vuelve a salir
    s.boss = None
    run(s, 2)
    assert all(e.kind != "boss" for e in s.enemies)


def test_boss_ignores_enemy_cap():
    s = invincible_pacifist()
    while s.spawn_enemy("basic"):
        pass
    assert len(s.enemies) == config.MAX_ENEMIES
    assert s.spawn_enemy("boss") is not None


def test_boss_death_drops_many_gems_and_clears_bar():
    s = GameState(seed=0)
    boss = s.spawn_enemy("boss")
    assert boss is not None
    boss.hp = 0
    s._update_combat(0)
    d = ENEMY_DEFS["boss"]
    assert len(s.gems) == d["death_gems"]
    assert sum(g.value for g in s.gems) == d["death_gems"] * d["death_gem_value"]
    assert s.boss is None


def test_game_continues_after_boss():
    s = invincible_pacifist()
    s.elapsed = wave_defs.BOSS_TIME + 1
    s.boss_spawned = True
    n = len(s.enemies)
    run(s, 5)
    assert len(s.enemies) > n


def test_boss_pushes_small_enemies_out():
    boss = Enemy(500, 500, 0, 56, 30, kind="boss")
    small = [Enemy(500 + i, 500, 0, 14, 10) for i in range(5)]
    for _ in range(40):
        separate([boss] + small, 1.0)
    for e in small:
        assert ((e.x - boss.x) ** 2 + (e.y - boss.y) ** 2) ** 0.5 >= 56 + 14 - 1


# --- Criterio: 20 enemigos en pantalla a los 60 s --------------------------------


def test_at_least_20_enemies_on_screen_at_60s_if_none_killed():
    s = invincible_pacifist(seed=1)
    run(s, 60)
    cam = s.camera
    on_screen = [
        e
        for e in s.enemies
        if cam.x <= e.x <= cam.x + cam.view_w and cam.y <= e.y <= cam.y + cam.view_h
    ]
    assert len(on_screen) >= 20, len(on_screen)
