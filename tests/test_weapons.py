import pytest

from game.combat.weapon_defs import WEAPON_DEFS, WeaponDef
from game.combat.weapons import (
    WEAPON_KINDS,
    Projectile,
    ProjectileWeapon,
    Weapon,
    create_weapon,
    nearest_enemy,
    resolve_hits,
)
from game.core.state import GameState
from game.entities.enemy import Enemy
from game.entities.player import Player

BOLT = WEAPON_DEFS["magic_bolt"]


def enemy(x, y, hp=20):
    return Enemy(x, y, 0, 14, 10, hp=hp)


def owner():
    return Player(1000, 1000, 300, 16)


# --- Objetivo ---------------------------------------------------------------


def test_nearest_enemy_picks_closest():
    es = [enemy(1200, 1000), enemy(1000, 1050), enemy(900, 900), enemy(1000, 1300)]
    assert nearest_enemy(1000, 1000, es, 1000) is es[1]


def test_nearest_enemy_respects_range_and_ignores_dead():
    far = enemy(1000 + 500, 1000)
    assert nearest_enemy(1000, 1000, [far], 450) is None
    dead, alive = enemy(1010, 1000, hp=0), enemy(1100, 1000)
    assert nearest_enemy(1000, 1000, [dead, alive], 450) is alive


def test_nearest_enemy_many_random():
    import random

    rng = random.Random(7)
    for _ in range(50):
        es = [enemy(rng.uniform(0, 2000), rng.uniform(0, 2000)) for _ in range(30)]
        expected = min(es, key=lambda e: (e.x - 1000) ** 2 + (e.y - 1000) ** 2)
        assert nearest_enemy(1000, 1000, es, 10**6) is expected


# --- Disparo ----------------------------------------------------------------


def test_no_enemies_in_range_no_shot():
    w = create_weapon("magic_bolt")
    assert w.update(1.0, owner(), []) == []
    assert w.update(1.0, owner(), [enemy(1000 + BOLT.range + 50, 1000)]) == []


def test_fires_at_nearest_then_respects_cooldown():
    w = create_weapon("magic_bolt")
    o = owner()
    es = [enemy(1300, 1000), enemy(1000, 1100)]
    shots = w.update(0.0, o, es)
    assert len(shots) == 1
    pr = shots[0]
    assert pr.vx == pytest.approx(0) and pr.vy == pytest.approx(BOLT.projectile_speed)
    assert pr.damage == BOLT.damage
    assert w.update(BOLT.cooldown - 0.01, o, es) == []
    assert len(w.update(0.02, o, es)) == 1


def test_projectile_expires_at_range():
    pr = Projectile(0, 0, 100, 0, 10, 5, max_distance=50)
    pr.update(0.4)
    assert pr.alive
    pr.update(0.2)
    assert not pr.alive


def test_projectile_hits_once_and_disappears():
    a, b = enemy(100, 100), enemy(100, 100)
    pr = Projectile(100, 100, 0, 0, 10, 5, 999)
    resolve_hits([pr], [a, b])
    assert not pr.alive
    assert sorted([a.hp, b.hp]) == [10, 20]
    assert (a.flash > 0) != (b.flash > 0)


# --- Vida de enemigos ---------------------------------------------------------


def test_enemy_dies_at_zero_hp():
    e = enemy(0, 0, hp=20)
    e.take_damage(10)
    assert e.alive and e.hp == 10
    e.take_damage(15)
    assert e.hp == 0 and not e.alive


def test_state_removes_dead_enemies_and_counts_kills():
    s = GameState(seed=0)
    p = s.player
    target = Enemy(p.x + 100, p.y, 0, 14, 10, hp=20)
    s.enemies.append(target)
    shots_needed = -(-20 // BOLT.damage)
    for _ in range(int(60 * (BOLT.cooldown * shots_needed + 1))):
        s.update(1 / 60)
        if target not in s.enemies:
            break
    assert target not in s.enemies
    assert s.kills >= 1


def test_hit_flash_fades():
    e = enemy(0, 0)
    e.take_damage(1)
    assert e.flash > 0
    e.tick(1.0)
    assert e.flash == 0


# --- Extensibilidad -----------------------------------------------------------


def test_new_weapon_only_needs_a_definition():
    defs = {
        "test_gun": WeaponDef(
            kind="projectile",
            name="Test",
            damage=99,
            cooldown=0.1,
            projectile_speed=100.0,
            range=300.0,
            projectile_radius=3,
            spread=0.2,
        )
    }
    w = create_weapon("test_gun", defs)
    assert isinstance(w, ProjectileWeapon)
    shots = w.update(0, owner(), [enemy(1100, 1000)])
    assert shots[0].damage == 99


def test_all_defs_build_and_kinds_are_weapons():
    for wid in WEAPON_DEFS:
        assert isinstance(create_weapon(wid), Weapon)
    for cls in WEAPON_KINDS.values():
        assert issubclass(cls, Weapon)


def test_weapon_damage_and_cooldown_apply_player_modifiers():
    from game.progression.upgrades import Modifiers

    w = create_weapon("magic_bolt")
    assert w.damage() == BOLT.damage
    assert w.cooldown() == BOLT.cooldown
    mods = Modifiers(damage_mult=1.5, fire_rate_mult=2.0)
    assert w.damage(mods) == pytest.approx(BOLT.damage * 1.5)
    assert w.cooldown(mods) == pytest.approx(BOLT.cooldown / 2.0)


def test_shot_uses_the_weapon_effective_damage_and_cooldown():
    from game.progression.upgrades import Modifiers

    w = create_weapon("magic_bolt")
    mods = Modifiers(damage_mult=2.0, fire_rate_mult=4.0)
    owner = Player(0, 0, 100, 10)
    shots = w.update(0.0, owner, [enemy(50, 0)], mods)
    assert shots and shots[0].damage == pytest.approx(w.damage(mods))
    assert w.cooldown_left == pytest.approx(w.cooldown(mods))
