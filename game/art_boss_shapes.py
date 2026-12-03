"""Siluetas de jefe (carta 38): un cuerpo por forma, teñido con el color del jefe.

Cada forma dibuja en un lienzo de medio lado `HALF * r` y devuelve dónde va la
corona (game/art_bosses.py pone corona, alas y halo sobre cualquier forma). Las
medidas van en fracciones del radio: el mismo dibujo sirve para todos los tamaños.
"""

import math
from collections.abc import Callable
from dataclasses import dataclass

import pygame

from game import boss_defs
from game import palette as pal
from game.art_common import Point, canvas, circle, ellipse, line, mirrored, polygon, shade
from game.palette import Color
from game.validation import require

HALF = 1.3  # medio lado del lienzo del cuerpo, en radios


@dataclass(frozen=True)
class Body:
    surface: pygame.Surface
    crown_y: float  # altura de la base de la corona, en radios desde el centro (< 0 = arriba)


def lich(r: float, robe: Color) -> Body:
    """Lich: túnica larga, cráneo encapuchado, báculo con orbe y aura."""
    dark = shade(robe)
    surf, c = canvas(r * HALF)
    pygame.draw.circle(surf, pal.SPECTRAL_AURA, (round(c), round(c)), round(1.25 * r))
    staff_x = c + 0.78 * r
    line(surf, pal.OUTLINE, (staff_x, c - 0.85 * r), (staff_x, c + 0.95 * r), 7)
    line(surf, pal.BONE_SHADE, (staff_x, c - 0.85 * r), (staff_x, c + 0.95 * r), 3)
    robe_pts = [(-0.35, -0.35), (0.35, -0.35), (0.85, 0.95), (-0.85, 0.95)]
    polygon(surf, robe, _at(c, r, robe_pts))
    for dx in (-0.4, 0.0, 0.4):  # pliegues
        line(surf, dark, (c + dx * 0.4 * r, c - 0.1 * r), (c + dx * r, c + 0.9 * r), 3)
    sleeve = _at(c, r, [(0.3, -0.2), (0.85, 0.05), (0.7, 0.25), (0.25, 0.15)])
    polygon(surf, dark, sleeve)
    polygon(surf, dark, mirrored(sleeve, c))
    circle(surf, pal.SPECTRAL, (staff_x, c - 0.9 * r), 0.15 * r)  # orbe
    circle(surf, dark, (c, c - 0.45 * r), 0.45 * r)  # capucha
    circle(surf, pal.BONE, (c, c - 0.4 * r), 0.3 * r, outline=False)
    _eyes(surf, (c, c - 0.43 * r), 0.12 * r, 0.07 * r)
    return Body(surf, crown_y=-0.72)


def golem(r: float, stone: Color) -> Body:
    """Gólem: torso de bloques, brazos enormes con puños, runa en el pecho."""
    dark, light = shade(stone), pal.STONE_LIGHT
    surf, c = canvas(r * HALF)
    for side in (-1, 1):  # piernas
        polygon(surf, dark, _at(c, r, _box(side * 0.35, 0.75, 0.22, 0.22)))
    polygon(surf, stone, _at(c, r, [(-0.75, -0.5), (0.75, -0.5), (0.55, 0.62), (-0.55, 0.62)]))
    for side in (-1, 1):  # brazos y puños
        polygon(surf, dark, _at(c, r, _box(side * 0.92, 0.0, 0.18, 0.5)))
        circle(surf, light, (c + side * 0.92 * r, c + 0.6 * r), 0.24 * r)
    polygon(surf, stone, _at(c, r, _box(0.0, -0.68, 0.24, 0.2)))  # cabeza
    line(surf, pal.CRACK, (c - 0.5 * r, c - 0.3 * r), (c - 0.2 * r, c + 0.1 * r), 3)
    line(surf, pal.CRACK, (c + 0.45 * r, c + 0.05 * r), (c + 0.2 * r, c + 0.45 * r), 3)
    circle(surf, pal.SPECTRAL, (c, c + 0.05 * r), 0.16 * r)  # runa
    circle(surf, light, (c, c + 0.05 * r), 0.07 * r, outline=False)
    _eyes(surf, (c, c - 0.7 * r), 0.1 * r, 0.06 * r)
    return Body(surf, crown_y=-0.86)


def spider(r: float, hide: Color) -> Body:
    """Araña: cuatro pares de patas articuladas, abdomen con calavera, racimo de ojos."""
    dark = shade(hide)
    surf, c = canvas(r * HALF)
    for i, y in enumerate((-0.45, -0.2, 0.05, 0.3)):  # patas: hombro, rodilla, pie
        knee = (0.85, y - 0.45 + 0.12 * i)
        foot = (1.18, y + 0.35 + 0.15 * i)
        for side in (-1, 1):
            pts = [(c + side * x * r, c + yy * r) for x, yy in ((0.25, y), knee, foot)]
            for color, width in ((pal.OUTLINE, 9), (dark, 5)):
                line(surf, color, pts[0], pts[1], width)
                line(surf, color, pts[1], pts[2], width)
    ellipse(surf, hide, (c, c + 0.35 * r), (1.15 * r, 1.05 * r))  # abdomen
    circle(surf, pal.BONE, (c, c + 0.32 * r), 0.2 * r, outline=False)  # marca de calavera
    _eyes(surf, (c, c + 0.3 * r), 0.08 * r, 0.05 * r, color=pal.OUTLINE)
    circle(surf, dark, (c, c - 0.3 * r), 0.36 * r)  # cefalotórax
    _eyes(surf, (c, c - 0.38 * r), 0.12 * r, 0.07 * r)  # racimo de ojos
    _eyes(surf, (c, c - 0.26 * r), 0.22 * r, 0.05 * r)
    _eyes(surf, (c, c - 0.5 * r), 0.05 * r, 0.04 * r)
    for side in (-1, 1):  # colmillos
        fang = [(side * 0.06, -0.08), (side * 0.16, -0.08), (side * 0.1, 0.08)]
        polygon(surf, pal.BONE, _at(c, r, fang))
    return Body(surf, crown_y=-0.6)


def eye(r: float, iris: Color) -> Body:
    """Ojo flotante: globo con venas, iris del color del jefe y tentáculos colgando."""
    dark = shade(iris)
    surf, c = canvas(r * HALF)
    for i, x in enumerate((-0.5, -0.25, 0.0, 0.25, 0.5)):  # tentáculos: cadena de círculos
        for j in range(7):
            sway = 0.12 * math.sin(j * 0.9 + i * 1.7)
            size = 0.13 * (1 - j / 9)
            px, py = c + (x * (1 + j * 0.08) + sway) * r, c + (0.4 + j * 0.12) * r
            circle(surf, iris if j % 2 else dark, (px, py), size * r)
    circle(surf, pal.BONE, (c, c - 0.15 * r), 0.72 * r)  # globo
    for a in (0.4, 1.3, 2.4, 3.6, 4.6, 5.5):  # venas
        start = (c + math.cos(a) * 0.66 * r, c - 0.15 * r + math.sin(a) * 0.66 * r)
        end = (c + math.cos(a + 0.3) * 0.42 * r, c - 0.15 * r + math.sin(a + 0.3) * 0.42 * r)
        line(surf, dark, start, end, 2)
    circle(surf, iris, (c, c - 0.12 * r), 0.36 * r)
    circle(surf, pal.OUTLINE, (c, c - 0.12 * r), 0.16 * r, outline=False)
    circle(surf, pal.SPECTRAL, (c - 0.1 * r, c - 0.24 * r), 0.06 * r, outline=False)  # brillo
    return Body(surf, crown_y=-0.8)


def knight(r: float, tabard: Color) -> Body:
    """Caballero: armadura, yelmo con visera brillante, escudo y espada en alto."""
    steel, dark = pal.STONE_LIGHT, shade(tabard)
    surf, c = canvas(r * HALF)
    blade = _at(c, r, [(0.68, -1.15), (0.8, -1.15), (0.8, 0.25), (0.74, 0.35), (0.68, 0.25)])
    polygon(surf, pal.BONE, blade)  # espada
    polygon(surf, pal.LICH_CROWN, _at(c, r, _box(0.74, 0.3, 0.2, 0.05)))  # guarda
    for side in (-1, 1):  # piernas
        polygon(surf, steel, _at(c, r, _box(side * 0.22, 0.75, 0.16, 0.22)))
    polygon(surf, steel, _at(c, r, [(-0.55, -0.4), (0.55, -0.4), (0.42, 0.55), (-0.42, 0.55)]))
    polygon(surf, tabard, _at(c, r, [(-0.28, -0.3), (0.28, -0.3), (0.24, 0.62), (-0.24, 0.62)]))
    line(surf, dark, (c, c - 0.25 * r), (c, c + 0.55 * r), 3)
    for side in (-1, 1):  # hombreras
        circle(surf, steel, (c + side * 0.55 * r, c - 0.38 * r), 0.2 * r)
    circle(surf, steel, (c + 0.72 * r, c + 0.35 * r), 0.12 * r)  # mano en la empuñadura
    shield = [(-0.95, -0.2), (-0.45, -0.2), (-0.45, 0.35), (-0.7, 0.62), (-0.95, 0.35)]
    polygon(surf, tabard, _at(c, r, shield))
    circle(surf, pal.BONE, (c - 0.7 * r, c + 0.15 * r), 0.11 * r)  # emblema
    polygon(surf, steel, _at(c, r, [(-0.26, -0.95), (0.26, -0.95), (0.3, -0.42), (-0.3, -0.42)]))
    polygon(surf, pal.OUTLINE, _at(c, r, _box(0.0, -0.68, 0.22, 0.05)), outline=False)
    _eyes(surf, (c, c - 0.68 * r), 0.1 * r, 0.045 * r)
    return Body(surf, crown_y=-0.92)


def slime(r: float, goo: Color) -> Body:
    """Rey slime: una gota enorme con huesos adentro, ojos saltones y gotas que caen."""
    dark = shade(goo)
    surf, c = canvas(r * HALF)
    steps = 16  # cúpula: media elipse apoyada en el suelo
    blob = [
        (math.cos(math.pi * i / steps), 0.95 - math.sin(math.pi * i / steps) * 1.3)
        for i in range(steps + 1)
    ]
    polygon(surf, goo, _at(c, r, blob))
    ellipse(surf, dark, (c, c + 0.85 * r), (1.9 * r, 0.25 * r), outline=False)  # base
    line(surf, pal.BONE_SHADE, (c - 0.45 * r, c + 0.5 * r), (c + 0.05 * r, c + 0.62 * r), 5)
    circle(surf, pal.BONE_SHADE, (c + 0.4 * r, c + 0.45 * r), 0.12 * r)  # cráneo tragado
    ellipse(surf, pal.BONE, (c - 0.55 * r, c - 0.05 * r), (0.2 * r, 0.32 * r), outline=False)
    for side in (-1, 1):
        circle(surf, pal.BONE, (c + side * 0.3 * r, c - 0.05 * r), 0.2 * r)
        circle(surf, pal.OUTLINE, (c + side * 0.26 * r, c - 0.02 * r), 0.09 * r, outline=False)
    polygon(surf, dark, _at(c, r, [(-0.3, 0.25), (0.3, 0.25), (0.15, 0.38), (-0.15, 0.38)]))
    for x in (-0.7, 0.55):  # gotas
        circle(surf, goo, (c + x * r, c + 1.08 * r), 0.08 * r)
    return Body(surf, crown_y=-0.3)


def serpent(r: float, scales: Color) -> Body:
    """Serpiente: anillos enroscados, cuello alzado, cabeza con colmillos y cuernos."""
    dark = shade(scales)
    surf, c = canvas(r * HALF)
    for y, w, h in ((0.72, 2.0, 0.55), (0.4, 1.55, 0.5), (0.1, 1.1, 0.45)):  # anillos
        ellipse(surf, scales, (c, c + y * r), (w * r, h * r))
        line(surf, dark, (c - w * 0.35 * r, c + y * r), (c + w * 0.35 * r, c + y * r), 3)
    neck = [(-0.18, 0.05), (0.2, 0.05), (0.32, -0.45), (0.0, -0.5)]
    polygon(surf, scales, _at(c, r, neck))
    for i in range(3):  # escamas del vientre
        y = -0.05 - i * 0.14
        start, end = (c + (i * 0.04 - 0.08) * r, c + y * r), (c + 0.18 * r, c + y * r)
        line(surf, pal.BONE_SHADE, start, end, 2)
    hx = 0.15  # la cabeza mira un poco a la derecha
    for side in (-1, 1):  # cuernos
        horn = [(hx + side * 0.18, -0.72), (hx + side * 0.32, -1.0), (hx + side * 0.08, -0.76)]
        polygon(surf, pal.BONE, _at(c, r, horn))
    ellipse(surf, dark, (c + hx * r, c - 0.6 * r), (0.62 * r, 0.42 * r))  # cabeza
    for side in (-1, 1):  # colmillos
        fang = [(hx + side * 0.14, -0.45), (hx + side * 0.06, -0.45), (hx + side * 0.1, -0.3)]
        polygon(surf, pal.BONE, _at(c, r, fang))
    _eyes(surf, (c + hx * r, c - 0.65 * r), 0.14 * r, 0.06 * r)
    return Body(surf, crown_y=-0.76)


ShapeArt = Callable[[float, Color], Body]
SHAPE_ART: dict[str, ShapeArt] = {
    "lich": lich,
    "golem": golem,
    "spider": spider,
    "eye": eye,
    "knight": knight,
    "slime": slime,
    "serpent": serpent,
}

require(
    set(SHAPE_ART) == set(boss_defs.BOSS_SHAPES),
    "jefes",
    "cada silueta de BOSS_SHAPES necesita su dibujo (y viceversa)",
)


def _at(c: float, r: float, points: list[tuple[float, float]]) -> list[tuple[float, float]]:
    """Puntos en radios relativos al centro -> píxeles del lienzo."""
    return [(c + x * r, c + y * r) for x, y in points]


def _box(x: float, y: float, half_w: float, half_h: float) -> list[tuple[float, float]]:
    left, right, top, bottom = x - half_w, x + half_w, y - half_h, y + half_h
    return [(left, top), (right, top), (right, bottom), (left, bottom)]


def _eyes(
    surf: pygame.Surface, center: Point, gap: float, size: float, color: Color = pal.SPECTRAL
) -> None:
    """Par de ojos simétricos sin contorno, a `gap` px a cada lado de `center`."""
    for side in (-1, 1):
        circle(surf, color, (center[0] + side * gap, center[1]), size, outline=False)
