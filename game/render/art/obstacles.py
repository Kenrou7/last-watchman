"""Dibujo de los obstáculos con la estética de la necrópolis (ver docs/estetica.md).

Muros de ruinas en hileras de piedra, columnas vistas desde arriba y parcelas de
lápidas. Cada obstáculo se dibuja una vez (el renderer lo guarda) con una
semilla que sale de su posición: el mismo mapa se ve siempre igual.
"""

import random

import pygame

from game.render import palette as pal
from game.render.art.common import line
from game.world.obstacles import Obstacle, Rect

BRICK_H = 20  # px de cada hilera de piedras


def _local(rect: Rect, origin: tuple[float, float]) -> pygame.Rect:
    x, y, w, h = rect
    return pygame.Rect(round(x - origin[0]), round(y - origin[1]), round(w), round(h))


def _wall(surf: pygame.Surface, r: pygame.Rect, rng: random.Random) -> None:
    pygame.draw.rect(surf, pal.STONE_DARK, r)
    horizontal = r.w >= r.h
    length, depth = (r.w, r.h) if horizontal else (r.h, r.w)
    for row in range(0, depth, BRICK_H):
        pos = -rng.randint(0, 30)
        while pos < length:
            size = rng.randint(28, 46)
            a, b = max(pos, 0) + 1, min(pos + size, length) - 1
            if b > a:
                brick = (
                    pygame.Rect(r.x + a, r.y + row + 1, b - a, BRICK_H - 2)
                    if horizontal
                    else pygame.Rect(r.x + row + 1, r.y + a, BRICK_H - 2, b - a)
                )
                brick = brick.clip(r)
                shade = pal.STONE if rng.random() < 0.8 else pal.STONE_LIGHT
                pygame.draw.rect(surf, shade, brick, border_radius=2)
                line(surf, pal.STONE_LIGHT, brick.topleft, (brick.right - 2, brick.top), 1)
            pos += size
    pygame.draw.rect(surf, pal.OUTLINE, r, 2)


def _column(surf: pygame.Surface, r: pygame.Rect, rng: random.Random) -> None:
    pygame.draw.rect(surf, pal.STONE_DARK, r, border_radius=4)
    pygame.draw.rect(surf, pal.OUTLINE, r, 2, border_radius=4)
    radius = min(r.w, r.h) // 2 - 6
    pygame.draw.circle(surf, pal.STONE, r.center, radius)
    pygame.draw.circle(surf, pal.STONE_LIGHT, (r.centerx - 3, r.centery - 3), radius // 2)
    pygame.draw.circle(surf, pal.OUTLINE, r.center, radius, 2)
    if rng.random() < 0.5:
        line(surf, pal.CRACK, r.center, (r.centerx + radius // 2, r.centery + radius), 1)


def _tombs(surf: pygame.Surface, r: pygame.Rect, rng: random.Random) -> None:
    pygame.draw.rect(surf, pal.GRASS_DARK, r, border_radius=6)
    pygame.draw.rect(surf, pal.STONE_DARK, r, 2, border_radius=6)
    cell = 40
    for gy in range(r.top, r.bottom - cell + 1, cell):
        for gx in range(r.left, r.right - cell + 1, cell):
            w, h = rng.randint(20, 26), rng.randint(24, 30)
            stone = pygame.Rect(0, 0, w, h)
            stone.center = (gx + cell // 2 + rng.randint(-3, 3), gy + cell // 2)
            pygame.draw.rect(surf, pal.OUTLINE, stone.inflate(4, 4), border_radius=8)
            pygame.draw.rect(surf, pal.STONE, stone, border_radius=8)
            edge = stone.left + 3
            line(surf, pal.STONE_LIGHT, (edge, stone.top + 4), (edge, stone.bottom - 4), 1)
            if rng.random() < 0.5:
                cx, cy = stone.centerx, stone.top + 9
                line(surf, pal.STONE_DARK, (cx, cy - 4), (cx, cy + 5), 2)
                line(surf, pal.STONE_DARK, (cx - 4, cy), (cx + 4, cy), 2)


_PAINTERS = {"wall": _wall, "corner_wall": _wall, "column": _column, "tombs": _tombs}


def obstacle_surface(ob: Obstacle) -> pygame.Surface:
    """Imagen del obstáculo, del tamaño de su rectángulo envolvente."""
    bx, by, bw, bh = ob.bounds
    surf = pygame.Surface((round(bw), round(bh)), pygame.SRCALPHA)
    rng = random.Random(int(bx) * 7919 + int(by))
    paint = _PAINTERS[ob.kind]
    for rect in ob.rects:
        paint(surf, _local(rect, (bx, by)), rng)
    return surf
