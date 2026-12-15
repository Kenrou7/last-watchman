"""Anillos de élite: cada afijo tiene su color Y su forma propia.

El color solo no alcanza (daltonismo, pantallas apagadas): la marca se reconoce
en escala de grises. Cada marca es una función de `RING_MARKS`; `AFFIX_MARKS` dice
cuál usa cada afijo y se valida al importar, así un afijo nuevo sin marca falla al
arrancar. Todo se dibuja una sola vez, al armar el caché (nada por frame).

Cada marca se dibuja dos veces: primero `halo=True` (contorno oscuro, más gordo)
y encima el color, para que se lea sobre el suelo igual que los demás sprites.
"""

import math
from collections.abc import Callable, Mapping

import pygame

from game.core.validation import require_known
from game.entities.affix_defs import AFFIX_DEFS
from game.render import palette as pal
from game.render.art.common import Point, canvas
from game.render.palette import Color, ColorA

RING_ALPHA = 230
HALO_ALPHA = 160
LINE_W = 2  # grosor del trazo de color; el contorno oscuro es el doble
SPIKE = 5  # cuánto sobresale una púa (o entra un colmillo) del anillo, en px
SEGMENT_STEPS = 6  # puntos por tramo de arco: alcanza para radios de enemigo

MarkDraw = Callable[[pygame.Surface, Point, float, ColorA, bool], None]


def _width(halo: bool) -> int:
    return LINE_W * 2 if halo else LINE_W


def _ring(surf: pygame.Surface, c: Point, radius: float, ink: ColorA, halo: bool) -> None:
    pygame.draw.circle(surf, ink, (round(c[0]), round(c[1])), round(radius), _width(halo))


def _polar(c: Point, radius: float, angle: float) -> Point:
    return c[0] + radius * math.cos(angle), c[1] + radius * math.sin(angle)


def _sector(
    surf: pygame.Surface,
    ink: ColorA,
    c: Point,
    radius: float,
    span: tuple[float, float],
    halo: bool,
) -> None:
    """Tramo de anillo entre dos ángulos (radianes), como polígono: sin huecos en los extremos."""
    grow = 1 if halo else 0
    inner, outer = radius - LINE_W / 2 - grow, radius + LINE_W / 2 + grow
    a0, a1 = span[0] - grow / radius, span[1] + grow / radius
    angles = [a0 + (a1 - a0) * i / SEGMENT_STEPS for i in range(SEGMENT_STEPS + 1)]
    pts = [_polar(c, outer, a) for a in angles] + [_polar(c, inner, a) for a in reversed(angles)]
    pygame.draw.polygon(surf, ink, [(round(x), round(y)) for x, y in pts])


def _triangle(
    surf: pygame.Surface, ink: ColorA, tri: tuple[Point, Point, Point], halo: bool
) -> None:
    pts = [(round(x), round(y)) for x, y in tri]
    pygame.draw.polygon(surf, ink, pts)
    if halo:  # engorda el contorno oscuro alrededor de la púa
        pygame.draw.polygon(surf, ink, pts, LINE_W + 1)


def _double(surf: pygame.Surface, c: Point, radius: float, ink: ColorA, halo: bool) -> None:
    """Coraza: dos anillos concéntricos."""
    _ring(surf, c, radius, ink, halo)
    _ring(surf, c, radius - 4, ink, halo)


def _dashed(surf: pygame.Surface, c: Point, radius: float, ink: ColorA, halo: bool) -> None:
    """Velocidad: anillo cortado en 8 trazos."""
    step = math.tau / 8
    for i in range(8):
        _sector(surf, ink, c, radius, (i * step, i * step + step * 0.6), halo)


def _spikes(surf: pygame.Surface, c: Point, radius: float, ink: ColorA, halo: bool) -> None:
    """Estallido: anillo con 8 púas hacia afuera."""
    _ring(surf, c, radius, ink, halo)
    step = math.tau / 8
    for i in range(8):
        a = i * step + step / 2
        tri = (
            _polar(c, radius - 1, a - 0.2),
            _polar(c, radius + SPIKE + 1, a),
            _polar(c, radius - 1, a + 0.2),
        )
        _triangle(surf, ink, tri, halo)


def _crosses(surf: pygame.Surface, c: Point, radius: float, ink: ColorA, halo: bool) -> None:
    """Curación: anillo liso con una cruz (+) en cada punto cardinal."""
    _ring(surf, c, radius, ink, halo)
    arm = 4 + (1 if halo else 0)
    thick = 2 + (2 if halo else 0)
    for i in range(4):
        x, y = _polar(c, radius, i * math.pi / 2)
        for w, h in ((2 * arm + 1, thick), (thick, 2 * arm + 1)):
            rect = pygame.Rect(0, 0, w, h)
            rect.center = (round(x), round(y))
            pygame.draw.rect(surf, ink, rect)


def _split(surf: pygame.Surface, c: Point, radius: float, ink: ColorA, halo: bool) -> None:
    """División: dos medias lunas separadas por dos cortes anchos, a izquierda y derecha."""
    cut = math.radians(22)
    _sector(surf, ink, c, radius, (math.pi + cut, math.tau - cut), halo)
    _sector(surf, ink, c, radius, (cut, math.pi - cut), halo)


def _fangs(surf: pygame.Surface, c: Point, radius: float, ink: ColorA, halo: bool) -> None:
    """Sed de sangre: anillo con 4 pares de colmillos hacia adentro."""
    _ring(surf, c, radius, ink, halo)
    for i in range(4):
        mid = i * math.pi / 2 + math.pi / 4
        for off in (-0.2, 0.2):
            a = mid + off
            tri = (
                _polar(c, radius + 1, a - 0.1),
                _polar(c, radius - SPIKE - 2, a),
                _polar(c, radius + 1, a + 0.1),
            )
            _triangle(surf, ink, tri, halo)


RING_MARKS: dict[str, MarkDraw] = {
    "double": _double,
    "dashed": _dashed,
    "spikes": _spikes,
    "crosses": _crosses,
    "split": _split,
    "fangs": _fangs,
}

AFFIX_MARKS: dict[str, str] = {
    "armored": "double",
    "swift": "dashed",
    "explosive": "spikes",
    "regen": "crosses",
    "splitter": "split",
    "vampiric": "fangs",
}


def validate_marks(
    marks: Mapping[str, str], affixes: Mapping[str, object], drawers: Mapping[str, MarkDraw]
) -> None:
    """Todo afijo tiene una marca que existe, y no sobran marcas de afijos que no están."""
    for affix in affixes:
        require_known("marcas de afijo", "afijo sin marca", affix, marks)
    for affix, mark in marks.items():
        require_known("marcas de afijo", "afijo", affix, affixes)
        require_known(f"marca de {affix!r}", "marca", mark, drawers)


validate_marks(AFFIX_MARKS, AFFIX_DEFS, RING_MARKS)


def affix_ring(radius: float, color: Color, mark: str) -> pygame.Surface:
    """Anillo de un afijo de élite: contorno oscuro, el color encima y su marca."""
    draw = RING_MARKS[mark]
    surf, c = canvas(radius + SPIKE + 4)
    center = (c, c)
    draw(surf, center, radius, (*pal.OUTLINE, HALO_ALPHA), True)
    draw(surf, center, radius, (*color, RING_ALPHA), False)
    return surf
