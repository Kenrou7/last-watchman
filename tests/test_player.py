import math

import pytest

from game.entities.player import Player

MAP = 4000


def make(x=2000.0, y=2000.0):
    return Player(x, y, speed=300.0, radius=16)


def distance_moved(direction, dt=0.5):
    p = make()
    p.move(direction, dt, MAP, MAP)
    return math.hypot(p.x - 2000, p.y - 2000)


@pytest.mark.parametrize("diag", [(1, 1), (-1, 1), (1, -1), (-1, -1)])
def test_diagonal_speed_equals_straight(diag):
    assert distance_moved(diag) == pytest.approx(distance_moved((1, 0)))
    assert distance_moved((1, 0)) == pytest.approx(150.0)


def test_no_input_no_movement():
    assert distance_moved((0, 0)) == 0


@pytest.mark.parametrize("direction", [(-1, 0), (1, 0), (0, -1), (0, 1), (-1, -1), (1, 1)])
def test_player_never_leaves_map(direction):
    p = make()
    for _ in range(1000):
        p.move(direction, 0.1, MAP, MAP)
        assert p.radius <= p.x <= MAP - p.radius
        assert p.radius <= p.y <= MAP - p.radius


def test_clamps_at_edge_exactly():
    p = make(x=20, y=20)
    p.move((-1, -1), 1.0, MAP, MAP)
    assert (p.x, p.y) == (16, 16)
