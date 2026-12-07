"""Movimiento del jugador contra muros, también a velocidades muy altas."""

import pytest

from game.entities.player import Player
from game.entities.player_motion import walk
from game.world.obstacles import Obstacle, ObstacleMap

CELL = 40


def wall_map(*rects: tuple[float, float, float, float], size: float = 800) -> ObstacleMap:
    return ObstacleMap([Obstacle("wall", (r,)) for r in rects], size, size, CELL)


@pytest.mark.parametrize("speed", [300.0, 1_050.0, 5_000.0])
def test_fast_player_does_not_cross_thin_wall(speed):
    # muro vertical de una celda de grosor (lo más fino que genera el mapa)
    obstacles = wall_map((400, 0, CELL, 800))
    p = Player(300, 400, speed, 16)
    for _ in range(20):
        walk(p, (1, 0), 0.1, obstacles)  # 0.1 s = el dt máximo de un frame
    assert p.x == pytest.approx(400 - 16)


def test_fast_player_stays_inside_map():
    p = Player(400, 400, 50_000.0, 16)
    walk(p, (-1, -1), 0.1, wall_map(size=800))
    assert (p.x, p.y) == (16, 16)


def test_walk_moves_full_distance_in_open_field():
    p = Player(100, 100, 1_000.0, 16)
    walk(p, (1, 0), 0.1, wall_map(size=800))
    assert (p.x, p.y) == pytest.approx((200, 100))


def test_walk_still_slides_along_wall():
    obstacles = wall_map((400, 0, CELL, 800))
    p = Player(370, 400, 1_000.0, 16)
    walk(p, (1, 1), 0.1, obstacles)
    assert p.x == pytest.approx(384)
    assert p.y > 400 + 50  # avanzó en y aunque empuja contra el muro
