import random
from collections import Counter

import pytest

from game.bosses.boss_defs import BOSS_KIND
from game.core.state import GameState
from game.entities import entity_config
from game.entities.enemy import Enemy, separate
from game.entities.enemy_defs import ENEMY_DEFS
from game.world import wave_defs
from game.world.game_level import GameLevel
from game.world.spawner import build_enemy
from game.world.wave_defs import QuotaDef
from game.world.waves import (
    EnemyScaling,
    enemies_for_level,
    is_boss_level,
    kill_quota,
    pick_enemy_kind,
    scaling_for_level,
    unlock_level,
    wave_for_level,
)

WAVES = wave_defs.WAVES


def run(state, seconds, dt=1 / 60):
    for _ in range(int(round(seconds / dt))):
        state.update(dt)


def invincible_pacifist(seed=0):
    s = GameState(seed=seed)
    s.player.hp = s.player.max_hp = 10**9
    s.weapons = []
    return s


# --- Tabla de oleadas por nivel de juego ------------------------------------------


@pytest.mark.parametrize("i", range(len(WAVES)))
def test_wave_table_applies_by_game_level(i):
    row = WAVES[i]
    last = WAVES[i + 1].level - 1 if i + 1 < len(WAVES) else row.level
    for level in {row.level, last}:
        w = wave_for_level(level)
        assert w.spawn_interval == row.spawn_interval
        assert w.weights == row.weights


def test_endless_keeps_scaling_after_last_row():
    last = WAVES[-1]
    w1 = wave_for_level(last.level + 1)
    w5 = wave_for_level(last.level + 5)
    assert w5.spawn_interval < w1.spawn_interval < last.spawn_interval
    assert w5.weights == last.weights
    assert wave_for_level(10**4).spawn_interval == wave_defs.MIN_SPAWN_INTERVAL


def test_table_is_sorted_and_references_known_enemies():
    levels = [r.level for r in WAVES]
    assert levels == sorted(levels) and levels[0] == 1
    for r in WAVES:
        assert set(r.weights) <= set(ENEMY_DEFS)


@pytest.mark.parametrize("fn", [wave_for_level, scaling_for_level, kill_quota])
def test_level_functions_reject_level_zero(fn):
    with pytest.raises(ValueError):
        fn(0)


# --- Cuota de kills -------------------------------------------------------------------


@pytest.mark.parametrize(
    ("level", "quota"), [(1, 7), (10, 7), (11, 14), (20, 14), (21, 21), (50, 35), (100, 70)]
)
def test_quota_is_fixed_within_each_tier_of_ten(level, quota):
    assert kill_quota(level) == quota


def test_quota_follows_its_definition():
    q = QuotaDef(per_tier=5, tier_size=3, enemy_margin=2)
    assert [kill_quota(n, q) for n in range(1, 8)] == [5, 5, 5, 10, 10, 10, 15]
    assert enemies_for_level(4, q) == 20


@pytest.mark.parametrize(("level", "total"), [(1, 10), (10, 10), (11, 20), (50, 49), (100, 98)])
def test_each_level_spawns_the_quota_plus_a_margin(level, total):
    assert enemies_for_level(level) == total


def test_game_level_goes_up_when_the_quota_is_met():
    lvl = GameLevel()
    quota = lvl.quota
    for _ in range(quota - 1):
        assert not lvl.on_kill(is_boss=False)
    assert lvl.level == 1 and lvl.progress == pytest.approx((quota - 1) / quota)
    assert lvl.on_kill(is_boss=False)
    assert (lvl.level, lvl.kills, lvl.progress) == (2, 0, 0)
    assert lvl.quota == kill_quota(2)


def test_complete_quota_matches_reaching_it_kill_by_kill():
    by_kills, at_once = GameLevel(71), GameLevel(71)
    by_kills.spawned = at_once.spawned = 5
    at_once.kills = 3
    while not by_kills.on_kill(is_boss=False):
        pass
    at_once.complete_quota()
    for lvl in (by_kills, at_once):
        assert (lvl.level, lvl.kills, lvl.spawned) == (72, 0, 0)
        assert (lvl.quota, lvl.enemy_total) == (kill_quota(72), enemies_for_level(72))


def test_complete_quota_rejects_a_boss_level():
    lvl = GameLevel(wave_defs.BOSS_EVERY)
    with pytest.raises(ValueError):
        lvl.complete_quota()
    assert lvl.level == wave_defs.BOSS_EVERY


def test_state_counts_kills_towards_the_game_level():
    s = GameState(seed=0)
    for _ in range(s.game_level.quota):
        e = s.spawn_enemy("basic")
        assert e is not None
        e.hp = 0
        s._update_combat(0)
    assert s.game_level.level == 2


# --- Escalado de enemigos por nivel ---------------------------------------------------


def test_hp_damage_and_speed_grow_with_the_level():
    low, high = scaling_for_level(1), scaling_for_level(9)
    assert low.hp_mult == low.damage_mult == low.speed_mult == 1
    assert high.hp_mult > low.hp_mult
    assert high.damage_mult > low.damage_mult
    assert high.speed_mult > low.speed_mult
    weak = build_enemy("basic", 0, 0, low)
    strong = build_enemy("basic", 0, 0, high)
    assert strong.max_hp > weak.max_hp == ENEMY_DEFS["basic"].hp
    assert strong.damage > weak.damage == ENEMY_DEFS["basic"].damage
    assert strong.speed > weak.speed == ENEMY_DEFS["basic"].speed


def test_speed_respects_its_cap():
    cap = wave_defs.SCALING.speed_cap
    huge = scaling_for_level(10**4)
    assert build_enemy("basic", 0, 0, huge).speed == cap
    # Un tipo que ya es más rápido que el tope no acelera, pero tampoco se frena.
    assert ENEMY_DEFS["fast"].speed > cap
    assert build_enemy("fast", 0, 0, huge).speed == ENEMY_DEFS["fast"].speed
    assert EnemyScaling(speed_mult=1.5, speed_cap=100).speed(80) == 100


def test_cap_keeps_scaled_enemies_dodgeable():
    assert wave_defs.SCALING.speed_cap < entity_config.PLAYER_SPEED


def test_state_spawns_enemies_with_its_level_scaling():
    s = invincible_pacifist()
    s.game_level = GameLevel(9)
    s.update(1 / 60)
    assert s.spawner.interval == wave_for_level(9).spawn_interval
    e = s.spawn_enemy("basic")
    assert e is not None
    assert e.max_hp == pytest.approx(ENEMY_DEFS["basic"].hp * scaling_for_level(9).hp_mult)


# --- Desbloqueo de tipos ---------------------------------------------------------------


@pytest.mark.parametrize("kind", ["fast", "archer", "wolf", "tank"])
def test_each_kind_only_spawns_from_its_unlock_level(kind):
    unlock = unlock_level(kind)
    assert unlock is not None and unlock > 1
    rng = random.Random(0)
    before = Counter(pick_enemy_kind(wave_for_level(unlock - 1).weights, rng) for _ in range(2000))
    after = Counter(pick_enemy_kind(wave_for_level(unlock).weights, rng) for _ in range(2000))
    assert before[kind] == 0
    assert after[kind] > 0


def test_unlock_levels_from_the_card():
    assert {k: unlock_level(k) for k in ("basic", "archer", "wolf", "tank")} == {
        "basic": 1,
        "archer": 3,
        "wolf": 6,
        "tank": 8,
    }
    assert unlock_level("boss") is None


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
        d.speed,
        d.radius,
        d.damage,
        d.hp,
        d.xp,
    )


def test_type_roles():
    b, f, t = ENEMY_DEFS["basic"], ENEMY_DEFS["fast"], ENEMY_DEFS["tank"]
    assert f.hp < b.hp and f.speed > b.speed
    assert t.hp > b.hp and t.speed < b.speed and t.damage > b.damage


def test_all_three_types_appear_from_the_golem_level():
    s = invincible_pacifist(seed=4)
    s.game_level = GameLevel(unlock_level("tank") or 1)
    seen: set[str] = set()
    for _ in range(300):
        run(s, 0.1)
        seen.update(e.kind for e in s.enemies)
        s.enemies = s.enemies[-50:]  # que no tope en MAX_ENEMIES
        s.game_level.spawned = 0  # ni en el total de enemigos del nivel
    assert {"basic", "fast", "tank"} <= seen


def test_dead_enemy_drops_gem_worth_its_xp():
    s = GameState(seed=0)
    e = s.spawn_enemy("tank")
    assert e is not None
    e.hp = 0
    s._update_combat(0)
    assert [g.value for g in s.gems] == [ENEMY_DEFS["tank"].xp]


# --- Jefe ---------------------------------------------------------------------


def test_multiples_of_ten_are_boss_levels():
    assert [n for n in range(1, 31) if is_boss_level(n)] == [10, 20, 30]


def test_boss_level_does_not_advance_until_the_boss_dies():
    lvl = GameLevel(wave_defs.BOSS_EVERY)
    assert lvl.boss_level
    for _ in range(lvl.quota * 3):
        assert not lvl.on_kill(is_boss=False)
    assert lvl.level == wave_defs.BOSS_EVERY and lvl.progress == 0
    assert lvl.on_kill(is_boss=True)
    assert lvl.level == wave_defs.BOSS_EVERY + 1 and not lvl.boss_level


def test_boss_spawns_on_entering_a_boss_level():
    s = invincible_pacifist()
    s.game_level = GameLevel(wave_defs.BOSS_EVERY - 1)
    run(s, 0.5)
    assert s.boss is None
    s.game_level.kills = s.game_level.quota - 1
    e = s.spawn_enemy("basic")
    assert e is not None
    e.hp = 0
    run(s, 1 / 60)
    assert s.game_level.boss_level and s.level_break.active
    run(s, wave_defs.LEVEL_BREAK.duration)
    assert s.boss is None  # el jefe espera al cartel
    run(s, 2 / 60)
    assert s.boss is not None and s.boss.kind == BOSS_KIND
    run(s, 2)
    assert sum(1 for e in s.enemies if e.kind == BOSS_KIND) == 1


def test_state_boss_level_advances_only_with_the_boss_kill():
    s = invincible_pacifist()
    s.game_level = GameLevel(wave_defs.BOSS_EVERY)
    run(s, 1 / 60)
    boss = s.boss
    assert boss is not None
    for _ in range(s.game_level.quota + 5):
        e = s.spawn_enemy("basic")
        assert e is not None
        e.hp = 0
        s._update_combat(0)
    assert s.game_level.level == wave_defs.BOSS_EVERY
    boss.hp = 0
    s._update_combat(0)
    assert s.game_level.level == wave_defs.BOSS_EVERY + 1
    assert s.boss is None
    run(s, 2)
    assert all(e.kind != BOSS_KIND for e in s.enemies)  # no vuelve a salir fuera de su nivel


def test_boss_ignores_enemy_cap():
    s = invincible_pacifist()
    while s.spawn_enemy("basic"):
        pass
    assert len(s.enemies) == entity_config.MAX_ENEMIES
    s.game_level = GameLevel(wave_defs.BOSS_EVERY)
    s.start_boss_fight()
    assert s.boss in s.enemies and len(s.enemies) == entity_config.MAX_ENEMIES + 1


def test_boss_death_drops_many_gems_and_clears_bar():
    s = GameState(seed=0)
    s.game_level = GameLevel(wave_defs.BOSS_EVERY)
    fight = s.start_boss_fight()
    fight.boss.hp = 0
    s._update_combat(0)
    tier = fight.spec.tier
    assert len(s.gems) == tier.death_gems
    assert sum(g.value for g in s.gems) == tier.death_gems * tier.death_gem_value
    assert s.boss is None and s.boss_fight is None


def test_game_continues_after_boss():
    s = invincible_pacifist()
    s.game_level = GameLevel(wave_defs.BOSS_EVERY + 1)
    n = len(s.enemies)
    run(s, 5)
    assert len(s.enemies) > n


def test_boss_pushes_small_enemies_out():
    boss = Enemy(500, 500, 0, 56, 30, kind=BOSS_KIND)
    small = [Enemy(500 + i, 500, 0, 14, 10) for i in range(5)]
    for _ in range(40):
        separate([boss] + small, 1.0)
    for e in small:
        assert ((e.x - boss.x) ** 2 + (e.y - boss.y) ** 2) ** 0.5 >= 56 + 14 - 1


# --- Cantidad fija de enemigos por nivel ------------------------------------------


def test_no_more_enemies_appear_after_the_level_total():
    s = invincible_pacifist(seed=1)
    run(s, 60)
    total = s.game_level.enemy_total
    assert s.game_level.level == 1
    assert s.horde.spawned == s.game_level.spawned == total == len(s.enemies)
