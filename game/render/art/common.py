"""Primitivas de dibujo procedural compartidas por los sprites (ver docs/estetica.md).

Todo se dibuja una sola vez, al armar los cachés: nada de esto corre por frame.
Las siluetas llevan contorno oscuro (`palette.OUTLINE`) para leerse sobre el suelo.
"""

import math
from collections.abc import Sequence

import pygame

from game.render.palette import OUTLINE, Color, ColorA

Point = tuple[float, float]
OUTLINE_W = 2


def canvas(half: float) -> tuple[pygame.Surface, float]:
    """Superficie transparente cuadrada de lado ~2*half y su centro."""
    side = math.ceil(half * 2) + 2
    return pygame.Surface((side, side), pygame.SRCALPHA), side / 2


def ellipse(
    surf: pygame.Surface, color: Color, center: Point, size: Point, outline: bool = True
) -> None:
    """Elipse rellena centrada en `center`, con contorno oscuro opcional."""
    rect = pygame.Rect(0, 0, round(size[0]), round(size[1]))
    rect.center = (round(center[0]), round(center[1]))
    if outline:
        pygame.draw.ellipse(surf, OUTLINE, rect.inflate(OUTLINE_W * 2, OUTLINE_W * 2))
    pygame.draw.ellipse(surf, color, rect)


def circle(
    surf: pygame.Surface, color: Color | ColorA, center: Point, radius: float, outline: bool = True
) -> None:
    c = (round(center[0]), round(center[1]))
    if outline:
        pygame.draw.circle(surf, OUTLINE, c, round(radius) + OUTLINE_W)
    pygame.draw.circle(surf, color, c, max(1, round(radius)))


def polygon(
    surf: pygame.Surface, color: Color | ColorA, points: Sequence[Point], outline: bool = True
) -> None:
    pts = [(round(x), round(y)) for x, y in points]
    pygame.draw.polygon(surf, color, pts)
    if outline:
        pygame.draw.polygon(surf, OUTLINE, pts, OUTLINE_W)


def line(surf: pygame.Surface, color: Color, start: Point, end: Point, width: int = 2) -> None:
    a = (round(start[0]), round(start[1]))
    b = (round(end[0]), round(end[1]))
    pygame.draw.line(surf, color, a, b, width)


def mirrored(points: Sequence[Point], cx: float) -> list[Point]:
    """Refleja puntos respecto de la vertical x = cx (alas, hombros…)."""
    return [(2 * cx - x, y) for x, y in points]


def shade(color: Color, factor: float = 0.62) -> Color:
    """El mismo tono más oscuro (sombras y pliegues de un color variable)."""
    r, g, b = color
    return (round(r * factor), round(g * factor), round(b * factor))


def silhouette(surf: pygame.Surface, color: Color) -> pygame.Surface:
    """La misma forma, toda de un color: el parpadeo de impacto, pre-renderizado."""
    mask = pygame.mask.from_surface(surf)
    return mask.to_surface(setcolor=(*color, 255), unsetcolor=(0, 0, 0, 0))
