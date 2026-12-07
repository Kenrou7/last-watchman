"""Comportamientos de movimiento: rodeo, intercepción (lobo) y embestida (gólem)."""

import math
from dataclasses import dataclass, replace
from functools import partial
from typing import ClassVar

import pytest

from game.core.state import GameState
from game.core.validation import DefinitionError
from game.entities.enemy import Enemy
from game.entities.enemy_defs import ENEMY_DEFS, EnemyDef
from game.entities.enemy_movement import (
    MoveContext,
    approach_direction,
    intercept_target,
    move_enemies,
    surround_target,
    validate_behaviors,
)
from game.entities.movement_defs import ChargeDef, ChaseDef, InterceptDef, SurroundDef
from game.world.navigation import clear_line
from game.world.obstacles import Obstacle, ObstacleMap
from game.world.spawner import build_enemy
from game.world.waves import unlock_level

DT = 1 / 60


def _wolf_def() -> InterceptDef:
    d = ENEMY_DEFS["wolf"].movement
    assert isinstance(d, InterceptDef)
    return d


def _golem_def() -> ChargeDef:
    d = ENEMY_DEFS["tank"].movement
    assert isinstance(d, ChargeDef)
    return d


WOLF = _wolf_def()
GOLEM = _golem_def()


def wall_map(*rects: tuple[float, float, float, float], size: float = 4000) -> ObstacleMap:
    return ObstacleMap([Obstacle("wall", (r,)) for r in rects], size, size, 40)


def straight(_x: float, _y: float, tx: float, ty: float) -> tuple[float, float]:
    return tx, ty


def context(
    player: tuple[float, float],
    velocity: tuple[float, float] = (0.0, 0.0),
    ob: ObstacleMap | None = None,
) -> MoveContext:
    ob = ob if ob is not None else wall_map()
    return MoveContext(player, velocity, straight, partial(clear_line, ob), ob)


def step(enemies: list[Enemy], ctx: MoveContext, seconds: float) -> None:
    for _ in range(round(seconds / DT)):
        move_enemies(enemies, ctx, DT)


# --- Definiciones ---------------------------------------------------------------


@pytest.mark.parametrize(
    "build",
    [
        lambda: SurroundDef(radius=200, ratio=1.0),
        lambda: SurroundDef(radius=0, ratio=0.5),
        lambda: InterceptDef(lead_time=0, max_lead=100),
        lambda: InterceptDef(lead_time=1, max_lead=-1),
        lambda: ChargeDef(
            trigger_range=500,
            windup=0.5,
            speed=500,
            distance=400,  # menor que trigger_range
            stun=1,
            cooldown=1,
            approach=SurroundDef(radius=100, ratio=0.5),
        ),
        lambda: ChargeDef(
            trigger_range=300,
            windup=0,
            speed=500,
            distance=400,
            stun=1,
            cooldown=1,
            approach=SurroundDef(radius=100, ratio=0.5),
        ),
    ],
)
def test_invalid_movement_def_fails_on_load(build):
    with pytest.raises(DefinitionError):
        build()


def test_unknown_behavior_fails_validation():
    @dataclass(frozen=True)
    class Teleport:
        behavior: ClassVar[str] = "teleport"

    bad = {"x": EnemyDef("X", 1, 1, 1, 1, 1, (0, 0, 0), "skeleton", movement=Teleport())}  # type: ignore[arg-type]  # a propósito: un comportamiento que no existe
    with pytest.raises(DefinitionError):
        validate_behaviors(bad)


def test_wolf_unlocks_at_game_level_six_and_golem_at_eight():
    assert unlock_level("wolf") == 6
    assert unlock_level("tank") == 8


def test_wolf_is_slower_than_the_player():
    from game.entities import entity_config

    assert ENEMY_DEFS["wolf"].speed < entity_config.PLAYER_SPEED


# --- Intercepción ---------------------------------------------------------------


def test_interceptor_aims_at_player_when_still():
    wolf = build_enemy("wolf", 0, 0)
    assert intercept_target(wolf, WOLF, (1000, 500), (0, 0)) == (1000, 500)


def test_interceptor_aims_ahead_of_moving_player():
    wolf = build_enemy("wolf", 0, 0)
    tx, ty = intercept_target(wolf, WOLF, (1000, 500), (0, 300))
    assert tx == 1000
    assert ty > 500  # delante del jugador, que va hacia abajo


def test_interceptor_lead_is_capped():
    wolf = build_enemy("wolf", 0, 0)
    tx, ty = intercept_target(wolf, WOLF, (2000, 0), (0, 10_000))
    assert math.hypot(tx - 2000, ty) == pytest.approx(WOLF.max_lead)


def test_interceptor_lead_never_exceeds_distance_so_it_can_bite():
    wolf = build_enemy("wolf", 0, 0)
    tx, ty = intercept_target(wolf, WOLF, (50, 0), (0, 300))
    assert math.hypot(tx - 50, ty) == pytest.approx(50)


def test_wolf_cuts_ahead_while_a_chaser_falls_behind(monkeypatch):
    """Jugador corriendo hacia abajo: el lobo baja más que un perseguidor igual de rápido."""
    monkeypatch.setitem(ENEMY_DEFS, "chaser", replace(ENEMY_DEFS["wolf"], movement=ChaseDef()))
    wolf = build_enemy("wolf", 1000, 1000)
    chaser = build_enemy("chaser", 1000, 1000)  # persigue derecho; misma velocidad que el lobo
    step([wolf], context((1600, 1000), (0, 300)), 0.5)
    move_chaser = context((1600, 1000))  # sin velocidad: persecución pura
    step([chaser], move_chaser, 0.5)
    assert wolf.y > chaser.y + 20


# --- Rodeo -----------------------------------------------------------------------


def test_approach_directions_are_spread():
    angles = [math.atan2(*reversed(approach_direction(i))) for i in range(8)]
    quadrants = {(math.cos(a) > 0, math.sin(a) > 0) for a in angles}
    assert len(quadrants) == 4


def test_surround_target_converges_to_player_when_close():
    d = SurroundDef(radius=200, ratio=0.5)
    e = Enemy(1000, 1000, 100, 10, 1)
    e.approach_x, e.approach_y = 0.0, 1.0
    far = surround_target(e, d, (2000, 1000))
    near = surround_target(e, d, (1100, 1000))
    assert far == (2000, 1200)
    assert near == pytest.approx((1100, 1050))


def test_surrounding_enemies_spread_around_the_player():
    """Ocho esqueletos que llegan todos desde la izquierda terminan repartidos alrededor."""
    player = (2000.0, 2000.0)
    enemies = []
    for i in range(8):
        e = build_enemy("basic", 1300, 1900 + 25 * i)
        e.approach_x, e.approach_y = approach_direction(i)
        enemies.append(e)
    ctx = context(player)
    for _ in range(round(10 / DT)):
        move_enemies(enemies, ctx, DT)
        if all(math.hypot(e.x - player[0], e.y - player[1]) < 120 for e in enemies):
            break
    angles = [math.atan2(e.y - player[1], e.x - player[0]) for e in enemies]
    right_side = sum(1 for e in enemies if e.x > player[0])
    assert right_side >= 2  # no quedan todos del lado por el que llegaron
    assert max(angles) - min(angles) > math.pi


# --- Embestida -------------------------------------------------------------------


def golem_at(x: float, y: float) -> Enemy:
    return build_enemy("tank", x, y)


def test_charge_warns_and_stands_still_before_dashing():
    g = golem_at(1000, 1000)
    ctx = context((1000 + GOLEM.trigger_range - 10, 1000))
    move_enemies([g], ctx, DT)
    assert g.windup > 0
    start = (g.x, g.y)
    step([g], ctx, GOLEM.windup - 2 * DT)
    assert (g.x, g.y) == start
    assert g.charge_left == 0


def test_no_charge_without_line_of_sight():
    ob = wall_map((1100, 800, 40, 400))
    g = golem_at(1000, 1000)
    move_enemies([g], context((1250, 1000), ob=ob), DT)
    assert g.windup == 0


def test_charge_goes_in_a_straight_line_fast():
    g = golem_at(1000, 1000)
    step([g], context((1200, 1000)), GOLEM.windup + DT)
    assert g.charge_left > 0
    # El jugador se corre: la embestida sigue la dirección fijada al terminar el aviso.
    dodged = context((1200, 1600))
    x0 = g.x
    step([g], dodged, 0.2)
    assert g.y == pytest.approx(1000)
    assert g.x - x0 == pytest.approx(GOLEM.speed * 0.2, rel=0.05)
    assert GOLEM.speed > ENEMY_DEFS["tank"].speed * 4


def test_charge_stops_after_its_distance_and_stuns():
    g = golem_at(1000, 1000)
    ctx = context((1200, 1000))
    step([g], ctx, GOLEM.windup + GOLEM.distance / GOLEM.speed + 0.1)
    assert g.x == pytest.approx(1000 + GOLEM.distance, abs=1)
    assert g.stun > 0
    stunned_at = (g.x, g.y)
    step([g], ctx, GOLEM.stun - 0.2)
    assert (g.x, g.y) == stunned_at


def test_charge_is_cut_by_a_wall():
    ob = wall_map((1400, 800, 80, 400))
    g = golem_at(1000, 1000)
    ctx = context((1250, 1000), ob=ob)
    step([g], ctx, GOLEM.windup + 1.0)
    assert g.x + g.radius <= 1400
    assert g.x > 1300  # llegó hasta el muro
    assert g.stun > 0


def test_charge_does_not_leave_the_map():
    g = golem_at(150, 1000)
    step([g], context((40, 1000)), GOLEM.windup + 1.0)
    assert g.x >= g.radius


def test_after_stun_and_cooldown_it_approaches_again():
    g = golem_at(1000, 1000)
    ctx = context((1200, 1000))
    step([g], ctx, GOLEM.windup + GOLEM.distance / GOLEM.speed + 0.05)
    step([g], ctx, GOLEM.stun + 0.1)
    assert g.stun == 0
    assert g.windup == 0
    x = g.x
    step([g], ctx, 0.3)  # en cooldown: se acerca caminando, sin avisar
    assert g.windup == 0
    assert g.x < x


# --- En la partida ---------------------------------------------------------------


def test_spawned_enemies_get_different_approach_angles():
    s = GameState(seed=0)
    a = s.spawn_enemy("basic")
    b = s.spawn_enemy("basic")
    assert a is not None and b is not None
    assert (a.approach_x, a.approach_y) != (b.approach_x, b.approach_y)


def test_wolf_in_a_run_leads_a_moving_player(monkeypatch):
    """En la partida el lobo recibe la velocidad del jugador: corre hacia delante de él."""
    s = GameState(seed=0)
    s.set_obstacles(wall_map())
    monkeypatch.setattr(s.horde, "update_spawns", lambda *_: None)
    p = s.player
    wolf = build_enemy("wolf", p.x - 300, p.y)  # dentro de la zona con vista precalculada
    s.enemies = [wolf]
    for _ in range(10):
        s.update(DT, (0, 1))  # el jugador baja
    x0, y0 = wolf.x, wolf.y
    s.update(DT, (0, 1))
    heading = math.atan2(wolf.y - y0, wolf.x - x0)
    to_player = math.atan2(p.y - y0, p.x - x0)
    assert heading > to_player + 0.2  # más hacia abajo que el jugador


def test_surround_and_intercept_never_lead_out_of_the_map():
    """Jugador contra el borde derecho: el desvío y el adelanto no sacan a nadie del mapa."""
    ob = wall_map(size=2000)
    player = (1990.0, 1000.0)
    skeleton = build_enemy("basic", 1700, 1000)
    skeleton.approach_x, skeleton.approach_y = 1.0, 0.0
    wolf = build_enemy("wolf", 1700, 1100)
    step([skeleton, wolf], context(player, (300, 0), ob=ob), 5)
    for e in (skeleton, wolf):
        assert e.x <= 2000 - e.radius
