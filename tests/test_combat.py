import random
import time

import pytest

from game.combat import combat_config
from game.combat.combat import update_projectiles
from game.combat.weapons import NO_MODS, Projectile, Weapon
from game.core.state import GameState
from game.entities import entity_config
from game.entities.enemy import Enemy, separate
from game.entities.enemy_defs import ENEMY_DEFS
from game.entities.player import Player
from game.world.spawner import Spawner, spawn_position
from game.world.wave_defs import WAVES

BASIC = ENEMY_DEFS["basic"]


# --- Vida e invulnerabilidad -------------------------------------------------


def make_player():
    return Player(100, 100, 300, 16, max_hp=100, invulnerability=0.5)


def test_damage_respects_invulnerability():
    p = make_player()
    assert p.take_damage(10, "contact") is True
    assert p.hp == 90
    assert p.take_damage(10, "contact") is False  # inmediatamente después: invulnerable
    p.tick(0.49)
    assert p.take_damage(10, "contact") is False
    assert p.hp == 90
    p.tick(0.02)
    assert p.take_damage(10, "contact") is True
    assert p.hp == 80


def test_last_hit_is_the_cause_of_the_hit_that_landed():
    p = make_player()
    assert p.last_hit is None
    p.take_damage(10, "projectile")
    p.take_damage(10, "contact")  # invulnerable: no entra, no pisa la causa
    assert p.last_hit == "projectile"


def test_hp_never_negative_and_dies():
    p = make_player()
    p.take_damage(500, "contact")
    assert p.hp == 0
    assert not p.alive


def test_contact_in_state_hits_once_per_window():
    s = GameState(seed=1)
    p = s.player
    # Muchos enemigos encima del jugador: igual un solo golpe por ventana
    for _ in range(20):
        s.enemies.append(Enemy(p.x, p.y, 0, 14, 10, hp=1000))
    s.update(1 / 60)
    assert p.hp == 90
    for _ in range(10):  # ~0,17 s, todavía invulnerable
        s.update(1 / 60)
    assert p.hp == 90


# --- Persecución, separación y spawn ------------------------------------------


def test_enemy_chases_target_without_overshoot():
    e = Enemy(0, 0, 100, 14, 10)
    e.chase(50, 0, 1.0)
    assert (e.x, e.y) == (50, 0)
    e = Enemy(0, 0, 100, 14, 10)
    e.chase(300, 400, 0.5)
    assert (e.x, e.y) == pytest.approx((30, 40))


def test_separation_pushes_overlapping_enemies_apart():
    a, b = Enemy(100, 100, 0, 14, 10), Enemy(105, 100, 0, 14, 10)
    for _ in range(30):
        separate([a, b], 0.5)
    assert abs(b.x - a.x) == pytest.approx(28, abs=0.5)


def test_separation_handles_identical_positions():
    es = [Enemy(100, 100, 0, 14, 10) for _ in range(5)]
    for _ in range(50):
        separate(es, 0.5)
    positions = {(round(e.x, 3), round(e.y, 3)) for e in es}
    assert len(positions) == 5


def test_spawner_interval():
    sp = Spawner(1.5)
    assert sp.due(1.0) == 0
    assert sp.due(0.6) == 1
    assert sp.due(3.0) == 2


@pytest.mark.parametrize("player_pos", [(2000, 2000), (16, 16), (3984, 3984), (16, 3984)])
def test_spawn_is_outside_view_and_inside_map(player_pos):
    s = GameState(seed=0)
    s.player.x, s.player.y = player_pos
    s.camera.follow(*player_pos)
    cam, r = s.camera, BASIC.radius
    for _ in range(300):
        x, y = spawn_position(
            (cam.x, cam.y, cam.view_w, cam.view_h),
            entity_config.ENEMY_SPAWN_MARGIN,
            r,
            s.map_w,
            s.map_h,
            s.rng,
        )
        assert r <= x <= s.map_w - r and r <= y <= s.map_h - r
        fully_outside = (
            x + r <= cam.x
            or x - r >= cam.x + cam.view_w
            or y + r <= cam.y
            or y - r >= cam.y + cam.view_h
        )
        assert fully_outside
        sx, sy = cam.world_to_screen(x, y)  # cerca: dentro del margen
        assert (
            -entity_config.ENEMY_SPAWN_MARGIN - r
            <= sx
            <= cam.view_w + entity_config.ENEMY_SPAWN_MARGIN + r
        )
        assert (
            -entity_config.ENEMY_SPAWN_MARGIN - r
            <= sy
            <= cam.view_h + entity_config.ENEMY_SPAWN_MARGIN + r
        )


def test_enemies_spawn_over_time_and_respect_cap():
    s = GameState(seed=0)
    frames = int(WAVES[0].spawn_interval * 60) + 1
    for _ in range(frames):
        s.update(1 / 60)
    assert len(s.enemies) == 1
    for _ in range(entity_config.MAX_ENEMIES + 50):
        s.spawn_enemy()
    assert len(s.enemies) == entity_config.MAX_ENEMIES


# --- Game over y reinicio -----------------------------------------------------


def test_game_over_freezes_and_restart_resets():
    s = GameState(seed=0)
    s.player.hp = 1
    s.enemies.append(Enemy(s.player.x, s.player.y, 0, 14, 10, hp=1000))
    s.update(1 / 60)
    assert s.game_over
    t, pos = s.elapsed, (s.player.x, s.player.y)
    s.update(0.1, (1, 0))
    assert (s.elapsed, (s.player.x, s.player.y)) == (t, pos)  # congelado

    s.restart()
    assert not s.game_over
    assert s.player.hp == entity_config.PLAYER_MAX_HP
    assert s.enemies == []
    assert s.elapsed == 0


# --- Rendimiento --------------------------------------------------------------


def test_update_with_max_enemies_is_fast():
    """Presupuesto holgado en CPython: en el navegador (wasm) es ~3-5x más lento."""
    s = GameState(seed=0)
    s.player.hp = 10**9
    rng = random.Random(0)
    for _ in range(entity_config.MAX_ENEMIES):
        s.enemies.append(
            Enemy(
                rng.uniform(1500, 2500),
                rng.uniform(1500, 2500),
                BASIC.speed,
                BASIC.radius,
                0,
                hp=10**9,
            )
        )
    for _ in range(10):
        s.update(1 / 60)  # calentar
    start = time.perf_counter()
    frames = 60
    for _ in range(frames):
        s.update(1 / 60)
    per_frame_ms = (time.perf_counter() - start) / frames * 1000
    print(f"update con {len(s.enemies)} enemigos: {per_frame_ms:.2f} ms/frame")
    assert per_frame_ms < 3.0


def test_spawner_rejects_non_positive_interval():
    for interval in (0, -1):
        with pytest.raises(ValueError):
            Spawner(interval)


def test_spawn_position_fails_when_map_has_no_room_outside_view():
    with pytest.raises(RuntimeError):
        spawn_position((0, 0, 100, 100), 50, 10, 100, 100, random.Random(0))


class _Burst(Weapon):
    """Arma de prueba: dispara `n` proyectiles por frame."""

    def __init__(self, n: int) -> None:
        self.n = n

    def update(self, dt, owner, enemies, mods=NO_MODS, sees=None):
        return [Projectile(owner.x, owner.y, 1, 0, 1, 1, 1000) for _ in range(self.n)]


def test_projectile_count_is_capped():
    p = Player(0, 0, entity_config.PLAYER_SPEED, 16)
    alive = update_projectiles([_Burst(10)], p, [], NO_MODS, [], 1 / 60)
    assert len(alive) == 10
    for _ in range(combat_config.MAX_PROJECTILES):
        alive = update_projectiles([_Burst(10)], p, [], NO_MODS, alive, 1 / 60)
    assert len(alive) == combat_config.MAX_PROJECTILES


# --- Causa del golpe: contacto o embestida -------------------------------------


@pytest.mark.parametrize(("charging", "cause"), [(0.0, "contact"), (50.0, "charge")])
def test_contact_damage_cause_depends_on_charging(charging, cause):
    from game.combat.combat import contact_damage

    p = make_player()
    e = Enemy(p.x, p.y, 0, 14, 10, hp=10)
    e.charge_left = charging
    assert contact_damage([e], p) is e
    assert p.last_hit == cause
