import math

import pygame
import pytest

from game.bosses import boss_config
from game.bosses.fight import BossFight, build_boss
from game.bosses.gen import generate_boss
from game.bosses.marker import BossGlow, EdgeMarker, boss_marker
from game.core import config
from game.core.camera import Camera
from game.render import render_config
from game.render.boss import BossMarkerRenderer

W, H = config.SCREEN_WIDTH, config.SCREEN_HEIGHT
M = boss_config.BOSS_MARKER_MARGIN
TOP = boss_config.BOSS_MARKER_TOP
PLAYER = (2000.0, 2000.0)  # en el medio del mapa: queda en el centro de la pantalla


def camera() -> Camera:
    cam = Camera(W, H, config.MAP_WIDTH, config.MAP_HEIGHT)
    cam.follow(*PLAYER)
    return cam


def fight_at(x: float, y: float) -> BossFight:
    spec = generate_boss(10)
    return BossFight(spec, build_boss(spec, x, y))


def edge_marker(x: float, y: float) -> EdgeMarker:
    marker = boss_marker(fight_at(x, y), camera(), PLAYER)
    assert isinstance(marker, EdgeMarker)
    return marker


def angle_of(marker: EdgeMarker) -> float:
    return marker.angle_index * 2 * math.pi / boss_config.BOSS_MARKER_ANGLES


# --- Fuera de la pantalla ---------------------------------------------------------


def test_no_fight_no_marker():
    assert boss_marker(None, camera(), PLAYER) is None


def test_boss_to_the_right_sticks_to_right_edge():
    m = edge_marker(PLAYER[0] + 2000, PLAYER[1])
    assert (m.x, m.y) == (W - M, H / 2)
    assert m.angle_index == 0


@pytest.mark.parametrize(
    ("dx", "dy", "edge"),
    [(-2000, 0, "left"), (0, -1500, "top"), (0, 1500, "bottom"), (900, 900, "bottom")],
)
def test_marker_sits_on_the_edge_facing_the_boss(dx, dy, edge):
    m = edge_marker(PLAYER[0] + dx, PLAYER[1] + dy)
    on_edge = {"left": m.x == M, "top": m.y == TOP, "bottom": m.y == H - M}
    assert on_edge[edge]
    assert M <= m.x <= W - M and TOP <= m.y <= H - M
    # La flecha va en la dirección del jefe, desde el jugador (centro de la pantalla).
    assert math.isclose(math.atan2(m.y - H / 2, m.x - W / 2), math.atan2(dy, dx), abs_tol=1e-9)
    step = 2 * math.pi / boss_config.BOSS_MARKER_ANGLES
    diff = (angle_of(m) - math.atan2(dy, dx)) % (2 * math.pi)
    assert min(diff, 2 * math.pi - diff) <= step / 2 + 1e-9


def test_diagonal_corner():
    m = edge_marker(PLAYER[0] - 3000, PLAYER[1] - 3000)
    # 45° hacia arriba a la izquierda: toca primero el borde de arriba (la pantalla es ancha).
    assert m.y == TOP
    assert math.isclose(H / 2 - m.y, W / 2 - m.x)


def test_closer_boss_is_more_visible():
    far = edge_marker(PLAYER[0] + 3000, PLAYER[1])
    near = edge_marker(PLAYER[0] + W / 2 + 150, PLAYER[1])
    assert (
        boss_config.BOSS_MARKER_ALPHA_MIN
        <= far.alpha
        < near.alpha
        <= boss_config.BOSS_MARKER_ALPHA_MAX
    )


def test_player_against_screen_edge_still_points_inside():
    cam = Camera(W, H, config.MAP_WIDTH, config.MAP_HEIGHT)
    player = (5.0, 5.0)  # rincón del mapa: la cámara se frena y el jugador queda en el borde
    cam.follow(*player)
    marker = boss_marker(fight_at(3000, 5), cam, player)
    assert isinstance(marker, EdgeMarker)
    assert (marker.x, marker.y) == (W - M, TOP)


def test_partly_visible_boss_is_not_off_screen():
    spec = generate_boss(10)
    x = PLAYER[0] + W / 2 + spec.radius / 2  # el centro afuera, pero el cuerpo asoma
    assert isinstance(boss_marker(fight_at(x, PLAYER[1]), camera(), PLAYER), BossGlow)


# --- En la pantalla ---------------------------------------------------------------


def test_boss_in_the_light_has_no_marker():
    assert boss_marker(fight_at(PLAYER[0] + 100, PLAYER[1]), camera(), PLAYER) is None
    edge = PLAYER[0] + render_config.LIGHT_RADIUS
    assert boss_marker(fight_at(edge, PLAYER[1]), camera(), PLAYER) is None


def test_boss_in_the_dark_glows_on_top_of_it():
    x, y = PLAYER[0] + 560, PLAYER[1] + 250
    marker = boss_marker(fight_at(x, y), camera(), PLAYER)
    assert isinstance(marker, BossGlow)
    assert (marker.x, marker.y) == camera().world_to_screen(x, y)
    assert 0 < marker.alpha <= boss_config.BOSS_GLOW_ALPHA


def test_glow_grows_with_darkness():
    def alpha(dx: float) -> int:
        marker = boss_marker(fight_at(PLAYER[0] + dx, PLAYER[1]), camera(), PLAYER)
        assert isinstance(marker, BossGlow)
        return marker.alpha

    assert (
        alpha(render_config.LIGHT_RADIUS + 60)
        < alpha(render_config.LIGHT_RADIUS + 200)
        < alpha(600)
    )


# --- Dibujado -------------------------------------------------------------------


def test_renderer_draws_only_with_a_marker():
    screen = pygame.Surface((W, H))
    renderer = BossMarkerRenderer()
    fight = fight_at(PLAYER[0] + 2000, PLAYER[1])
    renderer.draw(screen, None, None)
    renderer.draw(screen, fight, None)
    assert pygame.transform.average_color(screen)[:3] == (0, 0, 0)  # nada dibujado
    renderer.draw(screen, fight, boss_marker(fight, camera(), PLAYER))
    assert screen.get_at((W - M, H // 2))[:3] != (0, 0, 0)


def test_arrow_rotations_are_cached():
    renderer = BossMarkerRenderer()
    screen = pygame.Surface((W, H))
    fight = fight_at(PLAYER[0] + 2000, PLAYER[1])
    marker = boss_marker(fight, camera(), PLAYER)
    renderer.draw(screen, fight, marker)
    first = renderer._arrow._rotated[0]
    renderer.draw(screen, fight, marker)
    assert renderer._arrow._rotated[0] is first
    assert len(renderer._arrow._rotated) == 1
