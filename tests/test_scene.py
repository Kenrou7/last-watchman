"""Cuentas del escenario: qué tiles de suelo se dibujan y dónde va la luz del farol."""

import pytest

from game.render.scene import light_layout, tile_variant, visible_tiles

VIEW = (1280, 720)
MAP = (4000, 4000)
TILE = 256


def _area(rects):
    return sum(w * h for *_, w, h in rects)


def _tile_rects(tiles):
    return [(*t.dest, *t.size) for t in tiles]


def _clipped_area(rects, view):
    total = 0
    for x, y, w, h in rects:
        cw = min(x + w, view[0]) - max(x, 0)
        ch = min(y + h, view[1]) - max(y, 0)
        total += max(0, cw) * max(0, ch)
    return total


@pytest.mark.parametrize("cam", [(0, 0), (1000.7, 333.2), (2720, 3280), (100.5, 3279.9)])
def test_tiles_cover_the_view_exactly_inside_the_map(cam):
    tiles = visible_tiles(cam[0], cam[1], VIEW, MAP, TILE, 4)
    # Los tiles no se pisan y cubren toda la vista (la cámara nunca muestra afuera acá).
    assert _clipped_area(_tile_rects(tiles), VIEW) == VIEW[0] * VIEW[1]
    assert len({t.dest for t in tiles}) == len(tiles)


def test_tiles_are_clipped_at_the_map_edge():
    tiles = visible_tiles(MAP[0] - VIEW[0], MAP[1] - VIEW[1], VIEW, MAP, TILE, 4)
    last = max(tiles, key=lambda t: t.dest)
    assert last.size == (MAP[0] % TILE, MAP[1] % TILE)
    assert last.dest[0] + last.size[0] == VIEW[0]
    assert last.dest[1] + last.size[1] == VIEW[1]


def test_view_partly_outside_the_map_only_draws_map_tiles():
    tiles = visible_tiles(-300, -200, VIEW, MAP, TILE, 4)
    assert min(t.dest for t in tiles) == (300, 200)
    assert _clipped_area(_tile_rects(tiles), VIEW) == (VIEW[0] - 300) * (VIEW[1] - 200)


def test_tile_variant_is_stable_and_uses_every_variant():
    variants = {tile_variant(tx, ty, 4) for tx in range(16) for ty in range(16)}
    assert variants == {0, 1, 2, 3}
    assert tile_variant(5, 9, 4) == tile_variant(5, 9, 4)
    # Vecinos no siempre iguales: no se ve una grilla repetida
    row = [tile_variant(tx, 0, 4) for tx in range(8)]
    assert len(set(row)) > 1


def test_light_centered_on_screen_covers_it_without_strips():
    dest, strips = light_layout((640, 360), VIEW, VIEW)
    assert dest == (0, 0)
    assert strips == []


@pytest.mark.parametrize("center", [(80, 360), (1200, 50), (640, 700), (30, 690)])
def test_light_off_center_leaves_strips_that_cover_the_rest(center):
    dest, strips = light_layout(center, VIEW, VIEW)
    covered = _clipped_area([(*dest, *VIEW)], VIEW)
    assert covered + _area(strips) == VIEW[0] * VIEW[1]
    assert all(w > 0 and h > 0 for *_, w, h in strips)


def test_light_far_away_darkens_the_whole_view():
    _, strips = light_layout((5000, 5000), VIEW, VIEW)
    assert strips == [(0, 0, *VIEW)]
