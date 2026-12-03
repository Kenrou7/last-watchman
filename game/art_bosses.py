"""Jefes: la silueta y el color del jefe, con los accesorios de su categoría.

Siluetas en game/art_boss_shapes.py (lich, gólem, araña…). Super jefe: corona y
un par de alas. Mega jefe: además halo. Divinidad: dos pares de alas. Forma,
color y tamaño salen del `BossSpec` (game/boss_gen.py). Se dibuja una vez por
jefe (game/sprites.py), nunca por frame.
"""

import math

import pygame

from game import palette as pal
from game.art_boss_shapes import SHAPE_ART
from game.art_common import Point, canvas, mirrored, polygon
from game.boss_gen import BossSpec

HALO_ABOVE_CROWN = 0.53  # radios entre la base de la corona y el halo


def boss_art(spec: BossSpec) -> pygame.Surface:
    r, tier = spec.radius, spec.tier
    body = SHAPE_ART[spec.shape](r, spec.color)
    surf, c = canvas(r * 1.75)
    if tier.halo:
        _halo(surf, c, r, c + (body.crown_y - HALO_ABOVE_CROWN) * r)
    for pair in range(tier.wings):
        _wings(surf, c, r, pair)
    surf.blit(body.surface, body.surface.get_rect(center=(round(c), round(c))))
    if tier.crown:
        _crown(surf, c, r, c + body.crown_y * r)
    return surf


def _crown(surf: pygame.Surface, c: float, r: float, base: float) -> None:
    """Corona de cinco puntas con la base en la altura `base` (píxeles)."""
    points = [(-0.32, 0.0), (-0.32, -0.3), (-0.16, -0.14), (0.0, -0.36), (0.16, -0.14)]
    points += [(0.32, -0.3), (0.32, 0.0)]
    polygon(surf, pal.LICH_CROWN, [(c + x * r, base + y * r) for x, y in points])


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


def _halo(surf: pygame.Surface, c: float, r: float, y: float) -> None:
    rect = pygame.Rect(0, 0, round(0.9 * r), round(0.32 * r))
    rect.center = (round(c), round(y))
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
