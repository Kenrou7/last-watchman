"""Jefes: un lich con el color de su túnica y los accesorios de su categoría.

Jefe: lich encapuchado. Super jefe: corona y un par de alas. Mega jefe: además
halo. Divinidad: dos pares de alas. El color y el tamaño salen del `BossSpec`
(game/boss_gen.py). Se dibuja una vez por jefe (game/sprites.py), nunca por frame.
"""

import math

import pygame

from game import palette as pal
from game.art_common import Point, canvas, circle, line, mirrored, polygon, shade
from game.boss_gen import BossSpec
from game.palette import Color


def boss_art(spec: BossSpec) -> pygame.Surface:
    r, tier = spec.radius, spec.tier
    surf, c = canvas(r * 1.75)
    if tier.halo:
        _halo(surf, c, r)
    for pair in range(tier.wings):
        _wings(surf, c, r, pair)
    body = lich(r, spec.color, tier.crown)
    surf.blit(body, body.get_rect(center=(round(c), round(c))))
    return surf


def lich(r: float, robe: Color, crown: bool) -> pygame.Surface:
    """Lich: túnica larga, cráneo encapuchado (con corona), báculo con orbe y aura."""
    dark = shade(robe)
    surf, c = canvas(r * 1.3)
    pygame.draw.circle(surf, pal.SPECTRAL_AURA, (round(c), round(c)), round(1.25 * r))
    staff_x = c + 0.78 * r
    line(surf, pal.OUTLINE, (staff_x, c - 0.85 * r), (staff_x, c + 0.95 * r), 7)
    line(surf, pal.BONE_SHADE, (staff_x, c - 0.85 * r), (staff_x, c + 0.95 * r), 3)
    robe_pts = [
        (c - 0.35 * r, c - 0.35 * r),
        (c + 0.35 * r, c - 0.35 * r),
        (c + 0.85 * r, c + 0.95 * r),
        (c - 0.85 * r, c + 0.95 * r),
    ]
    polygon(surf, robe, robe_pts)
    for dx in (-0.4, 0.0, 0.4):  # pliegues
        line(surf, dark, (c + dx * 0.4 * r, c - 0.1 * r), (c + dx * r, c + 0.9 * r), 3)
    sleeve = [
        (c + 0.3 * r, c - 0.2 * r),
        (c + 0.85 * r, c + 0.05 * r),
        (c + 0.7 * r, c + 0.25 * r),
        (c + 0.25 * r, c + 0.15 * r),
    ]
    polygon(surf, dark, sleeve)
    polygon(surf, dark, mirrored(sleeve, c))
    circle(surf, pal.SPECTRAL, (staff_x, c - 0.9 * r), 0.15 * r)  # orbe
    circle(surf, dark, (c, c - 0.45 * r), 0.45 * r)  # capucha
    circle(surf, pal.BONE, (c, c - 0.4 * r), 0.3 * r, outline=False)
    for side in (-1, 1):
        circle(surf, pal.SPECTRAL, (c + side * 0.12 * r, c - 0.43 * r), 0.07 * r, outline=False)
    if crown:
        points = [
            (c - 0.32 * r, c - 0.72 * r),
            (c - 0.32 * r, c - 1.02 * r),
            (c - 0.16 * r, c - 0.86 * r),
            (c, c - 1.08 * r),
            (c + 0.16 * r, c - 0.86 * r),
            (c + 0.32 * r, c - 1.02 * r),
            (c + 0.32 * r, c - 0.72 * r),
        ]
        polygon(surf, pal.LICH_CROWN, points)
    return surf


def _wings(surf: pygame.Surface, c: float, r: float, pair: int) -> None:
    """Un par de alas óseas detrás de la espalda; el segundo par, más abajo y más chico."""
    size = r * (1.0 - 0.25 * pair)
    root = (c + 0.2 * r, c - 0.25 * r + pair * 0.45 * r)
    tips = [math.radians(a) for a in (-40, -15, 10)]  # dedos del ala, desde el hombro
    wing: list[Point] = [root]
    for i, a in enumerate(tips):
        reach = size * (1.45 - 0.2 * i)
        wing.append((root[0] + math.cos(a) * reach, root[1] + math.sin(a) * reach))
        wing.append((root[0] + math.cos(a) * reach * 0.6, root[1] + math.sin(a) * reach * 0.6 + 6))
    polygon(surf, pal.BOSS_WING, wing)
    polygon(surf, pal.BOSS_WING, mirrored(wing, c))


def _halo(surf: pygame.Surface, c: float, r: float) -> None:
    rect = pygame.Rect(0, 0, round(0.9 * r), round(0.32 * r))
    rect.center = (round(c), round(c - 1.25 * r))
    pygame.draw.ellipse(surf, pal.OUTLINE, rect.inflate(4, 4), 5)
    pygame.draw.ellipse(surf, pal.BOSS_HALO, rect, 3)


# --- Peligros de los patrones (game/boss_patterns.py) ------------------------


def hazard_area(radius: float, warning: bool) -> pygame.Surface:
    """Zona o círculo de invocación: aviso = borde magenta; activo = relleno brillante."""
    surf, c = canvas(radius + 2)
    center = (round(c), round(c))
    if warning:
        pygame.draw.circle(surf, pal.CURSE_GLOW_FAINT, center, round(radius))
        pygame.draw.circle(surf, pal.CURSE_WARN, center, round(radius), 3)
    else:
        pygame.draw.circle(surf, pal.CURSE_GLOW, center, round(radius))
        pygame.draw.circle(surf, pal.CURSE, center, round(radius), 3)
    return surf


def hazard_dot(radius: float, warning: bool) -> pygame.Surface:
    """Un tramo de línea (embestida, ráfaga, rayo): se repite a lo largo del segmento."""
    surf, c = canvas(radius + 1)
    center = (round(c), round(c))
    if warning:
        pygame.draw.circle(surf, pal.CURSE_WARN, center, max(2, round(radius * 0.35)))
    else:
        pygame.draw.circle(surf, pal.CURSE_GLOW, center, round(radius))
        pygame.draw.circle(surf, pal.CURSE_CORE, center, max(2, round(radius * 0.4)))
    return surf
