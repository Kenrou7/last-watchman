"""Ataques a distancia: distancia preferida, vista, aviso, muros, invulnerabilidad y tope."""

import math
from dataclasses import replace
from functools import partial

import pytest

from game.combat.weapons import Projectile
from game.core.state import GameState
from game.core.validation import DefinitionError
from game.entities import entity_config
from game.entities.attack_defs import RangedAttackDef
from game.entities.enemy import Enemy
from game.entities.enemy_attacks import move_enemy, update_attacks, update_enemy_projectiles
from game.entities.enemy_defs import ENEMY_DEFS
from game.entities.player import Player
from game.world.navigation import clear_line
from game.world.obstacles import Obstacle, ObstacleMap
from game.world.spawner import build_enemy
from game.world.waves import unlock_level

DT = 1 / 60


def ranged(kind: str) -> RangedAttackDef:
    attack = ENEMY_DEFS[kind].ranged
    assert attack is not None
    return attack


ARCHER = ranged("archer")
# Anillo genérico (ningún enemigo común lo usa; los jefes disparan por game/bosses/patterns.py).
RING = RangedAttackDef(
    pattern="ring",
    cooldown=2.0,
    windup=0.5,
    speed=300,
    damage=10,
    radius=6,
    max_distance=800,
    trigger_range=700,
    needs_sight=False,
    count=12,
)
RING_DEFS = {"ringer": replace(ENEMY_DEFS["archer"], name="Anillo", ranged=RING)}


def ringer_at(x: float, y: float) -> Enemy:
    e = Enemy(x, y, 0, 20, 10, kind="ringer")
    e.attack_cooldown = 0
    return e


def wall_map(*rects: tuple[float, float, float, float], size: float = 2000) -> ObstacleMap:
    return ObstacleMap([Obstacle("wall", (r,)) for r in rects], size, size, 40)


def sees_on(ob: ObstacleMap):
    return partial(clear_line, ob)


def straight(_x: float, _y: float, tx: float, ty: float) -> tuple[float, float]:
    return tx, ty


def archer_at(x: float, y: float, cooldown: float = 0.0) -> Enemy:
    e = build_enemy("archer", x, y)
    e.attack_cooldown = cooldown
    return e


# --- Definiciones ---------------------------------------------------------------


def valid_args(**over):
    args = dict(
        pattern="aimed",
        cooldown=1.0,
        windup=0.4,
        speed=200.0,
        damage=5,
        radius=5,
        max_distance=500,
        trigger_range=500,
    )
    args.update(over)
    return args


@pytest.mark.parametrize(
    "over",
    [
        {"pattern": "spiral"},
        {"windup": 0},
        {"cooldown": -1},
        {"speed": 0},
        {"count": 3},  # count > 1 sin "ring"
        {"preferred_distance": 100, "distance_slack": 100},
        {"preferred_distance": 480, "distance_slack": 40},  # fuera de trigger_range
        {"damage": -1},
    ],
)
def test_invalid_attack_def_fails_on_load(over):
    with pytest.raises(DefinitionError):
        RangedAttackDef(**valid_args(**over))


def test_archer_projectile_is_slower_than_player():
    assert ARCHER.speed < entity_config.PLAYER_SPEED


# --- Distancia preferida ----------------------------------------------------------


def distance_after(start_dist: float, seconds: float, ob: ObstacleMap | None = None) -> float:
    ob = ob or wall_map()
    e = archer_at(1000 - start_dist, 1000, cooldown=99)
    for _ in range(int(seconds / DT)):
        move_enemy(e, ARCHER, (1000, 1000), straight, sees_on(ob), DT)
    return math.hypot(1000 - e.x, 1000 - e.y)


def test_archer_approaches_when_far():
    assert distance_after(800, 5) <= ARCHER.preferred_distance + ARCHER.distance_slack


def test_archer_backs_off_when_player_is_close():
    assert distance_after(100, 3) >= ARCHER.preferred_distance - ARCHER.distance_slack


def test_archer_holds_position_inside_preferred_band():
    assert distance_after(ARCHER.preferred_distance, 2) == pytest.approx(ARCHER.preferred_distance)


def test_archer_without_line_of_sight_keeps_approaching():
    ob = wall_map((800, 900, 40, 200))  # muro entre el arquero y el jugador
    assert distance_after(ARCHER.preferred_distance, 0.5, ob) < ARCHER.preferred_distance


def test_archer_stands_still_during_windup():
    e = archer_at(900, 1000)
    e.windup = 0.3
    move_enemy(e, ARCHER, (1000, 1000), straight, sees_on(wall_map()), DT)
    assert (e.x, e.y) == (900, 1000)


# --- Aviso y disparo --------------------------------------------------------------


def test_windup_always_precedes_the_shot():
    player = Player(1000, 1000, 0, 16)
    e = archer_at(1000 - ARCHER.preferred_distance, 1000)
    shots: list[Projectile] = []
    sees = sees_on(wall_map())
    elapsed_windup = 0.0
    while not shots:
        update_attacks([e], player, sees, shots, DT, cap=100)
        if not shots:
            assert e.windup > 0  # antes del disparo, siempre hay aviso en curso
            elapsed_windup += DT
        assert elapsed_windup < 5
    assert elapsed_windup == pytest.approx(ARCHER.windup, abs=DT * 1.01)
    assert e.windup == 0
    assert e.attack_cooldown == ARCHER.cooldown
    assert shots[0].vx > 0 and shots[0].vy == pytest.approx(0)


def test_archer_does_not_shoot_without_line_of_sight():
    ob = wall_map((800, 900, 40, 200))
    player = Player(1000, 1000, 0, 16)
    e = archer_at(1000 - ARCHER.preferred_distance, 1000)
    shots: list[Projectile] = []
    for _ in range(int(10 / DT)):
        update_attacks([e], player, sees_on(ob), shots, DT, cap=100)
    assert shots == []
    assert e.windup == 0


def test_shot_is_lost_if_player_hides_during_windup():
    player = Player(1000, 1000, 0, 16)
    e = archer_at(1000 - ARCHER.preferred_distance, 1000)
    shots: list[Projectile] = []
    update_attacks([e], player, sees_on(wall_map()), shots, DT, cap=100)
    assert e.windup > 0
    blocked = sees_on(wall_map((800, 900, 40, 200)))
    while e.windup > 0:
        update_attacks([e], player, blocked, shots, DT, cap=100)
    assert shots == []
    assert e.attack_cooldown == ARCHER.cooldown  # el ciclo vuelve a empezar


def test_ring_fires_count_projectiles_without_sight():
    ob = wall_map((900, 900, 40, 200))
    player = Player(1000, 1000, 0, 16)
    e = ringer_at(700, 1000)
    shots: list[Projectile] = []
    for _ in range(int((RING.windup + 0.1) / DT)):
        update_attacks([e], player, sees_on(ob), shots, DT, cap=100, defs=RING_DEFS)
    assert len(shots) == RING.count
    assert shots[0].vx > 0  # el primero apunta al jugador


def test_new_projectiles_respect_cap():
    player = Player(1000, 1000, 0, 16)
    e = ringer_at(700, 1000)
    shots = [Projectile(0, 0, 0, 0, 1, 1, 10) for _ in range(5)]
    for _ in range(int((RING.windup + 0.1) / DT)):
        update_attacks([e], player, sees_on(wall_map()), shots, DT, cap=8, defs=RING_DEFS)
    assert len(shots) == 8


# --- Proyectiles ----------------------------------------------------------------


def bolt(x: float, y: float, vx: float, damage: int = 10) -> Projectile:
    return Projectile(x, y, vx, 0, damage, 6, 900)


def test_walls_block_enemy_projectiles():
    ob = wall_map((500, 0, 40, 2000))
    player = Player(700, 400, 0, 16)
    shots = [bolt(400, 400, 230)]
    for _ in range(int(2 / DT)):
        shots = update_enemy_projectiles(shots, player, ob, DT)
    assert shots == []
    assert player.hp == player.max_hp


def test_enemy_projectile_damages_player():
    player = Player(700, 400, 0, 16)
    shots = update_enemy_projectiles([bolt(690, 400, 230)], player, wall_map(), DT)
    assert shots == []
    assert player.hp == player.max_hp - 10


def test_enemy_projectiles_respect_invulnerability():
    player = Player(700, 400, 0, 16)
    shots = [bolt(690, 400, 230), bolt(710, 400, -230)]
    shots = update_enemy_projectiles(shots, player, wall_map(), DT)
    assert shots == []  # los dos se consumen
    assert player.hp == player.max_hp - 10  # pero solo uno hace daño


def test_enemy_projectile_expires_after_max_distance():
    shot = Projectile(100, 100, 300, 0, 1, 4, 300)
    player = Player(1900, 1900, 0, 16)
    shots = [shot]
    for _ in range(int(1.2 / DT)):
        shots = update_enemy_projectiles(shots, player, wall_map(), DT)
    assert shots == []


# --- Integración ----------------------------------------------------------------


def test_archer_shoots_the_player_in_a_run(monkeypatch):
    s = GameState(seed=0)
    s.set_obstacles(wall_map(size=4000))
    monkeypatch.setattr(s.horde, "update_spawns", lambda *_: None)  # solo el arquero del test
    p = s.player
    p.hp = 10**6
    s.enemies = [archer_at(p.x - ARCHER.preferred_distance, p.y)]
    hp = p.hp
    for _ in range(int((ARCHER.windup + 1.5) / DT)):
        s.update(DT)
    assert p.hp < hp


def test_build_enemy_starts_with_attack_cooldown():
    assert build_enemy("archer", 0, 0).attack_cooldown == ARCHER.cooldown
    assert build_enemy("basic", 0, 0).attack_cooldown == 0


def test_archer_unlocks_at_game_level_three():
    assert unlock_level("archer") == 3


def test_shooter_without_preferred_distance_just_chases():
    e = ringer_at(500, 1000)
    e.speed = 100
    for _ in range(int(3 / DT)):
        move_enemy(e, RING, (1000, 1000), straight, sees_on(wall_map()), DT)
    assert e.x > 700  # se acerca aunque esté en rango de tiro: no se queda a distancia


def test_enemy_projectile_hit_records_projectile_as_the_cause():
    player = Player(700, 400, 0, 16)
    update_enemy_projectiles([bolt(690, 400, 230)], player, wall_map(), DT)
    assert player.last_hit == "projectile"
