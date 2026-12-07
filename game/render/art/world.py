"""Escenario pre-renderizado: tiles de suelo de la necrópolis y el mapa de luz del farol.

Los tiles se generan con una semilla fija y dejan libre un margen en los bordes
para que se puedan alternar sin costuras. La luz es una superficie opaca que se
multiplica sobre la escena (BLEND_RGB_MULT): blanco cálido al centro, niebla
fría afuera. Todo se arma una vez al arrancar.
"""

import random

import pygame

from game.render import palette as pal
from game.render.art.common import line
from game.render.palette import Color

MARGIN = 12  # px libres en el borde del tile para que no se corten los detalles


def _lerp(a: Color, b: Color, t: float) -> Color:
    r, g, bl = (round(x + (y - x) * t) for x, y in zip(a, b, strict=True))
    return (r, g, bl)


def _spot(rng: random.Random, size: int, pad: int) -> tuple[int, int]:
    lo, hi = MARGIN + pad, size - MARGIN - pad
    return rng.randint(lo, hi), rng.randint(lo, hi)


def _grass(surf: pygame.Surface, rng: random.Random, size: int) -> None:
    for _ in range(7):
        w, h = rng.randint(30, 70), rng.randint(16, 36)
        x, y = _spot(rng, size, 36)
        color = pal.GRASS if rng.random() < 0.6 else pal.GRASS_DARK
        pygame.draw.ellipse(surf, color, pygame.Rect(x - w // 2, y - h // 2, w, h))


def _slabs(surf: pygame.Surface, rng: random.Random, size: int) -> None:
    for _ in range(rng.randint(1, 3)):
        w, h = rng.randint(34, 64), rng.randint(22, 40)
        x, y = _spot(rng, size, 34)
        slab = pygame.Rect(x - w // 2, y - h // 2, w, h)
        pygame.draw.rect(surf, pal.STONE_DARK, slab.inflate(4, 4), border_radius=3)
        pygame.draw.rect(surf, pal.STONE, slab, border_radius=3)
        line(
            surf, pal.STONE_LIGHT, (slab.left + 3, slab.top + 1), (slab.right - 4, slab.top + 1), 1
        )
        if rng.random() < 0.5:
            _crack(surf, rng, (x, y), 3, 8)


def _crack(
    surf: pygame.Surface, rng: random.Random, start: tuple[int, int], steps: int, step: int
) -> None:
    x, y = start
    for _ in range(steps):
        nx, ny = x + rng.randint(-step, step), y + rng.randint(-step, step)
        line(surf, pal.CRACK, (x, y), (nx, ny), 1)
        x, y = nx, ny


def _bone(surf: pygame.Surface, rng: random.Random, size: int) -> None:
    x, y = _spot(rng, size, 10)
    dx, dy = rng.choice([(8, 0), (6, 5), (0, 8), (6, -5)])
    line(surf, pal.BONE_SHADE, (x - dx, y - dy), (x + dx, y + dy), 2)
    for ex, ey in ((x - dx, y - dy), (x + dx, y + dy)):
        pygame.draw.circle(surf, pal.BONE_SHADE, (ex, ey), 2)


def _dead_flower(surf: pygame.Surface, rng: random.Random, size: int) -> None:
    x, y = _spot(rng, size, 6)
    line(surf, pal.GRASS_DARK, (x, y), (x + rng.randint(-2, 2), y + 6), 1)
    for ox, oy in ((-2, 0), (2, 0), (0, -2), (0, 2)):
        surf.set_at((x + ox, y + oy), pal.DEAD_FLOWER)


def ground_tile(size: int, seed: int) -> pygame.Surface:
    """Tile opaco de suelo: tierra oscura, pasto, losas, grietas, huesos y flores muertas."""
    rng = random.Random(seed)
    surf = pygame.Surface((size, size))
    surf.fill(pal.GROUND)
    _grass(surf, rng, size)
    _slabs(surf, rng, size)
    for _ in range(rng.randint(1, 2)):
        _crack(surf, rng, _spot(rng, size, 30), 4, 9)
    for _ in range(rng.randint(0, 2)):
        _bone(surf, rng, size)
    for _ in range(rng.randint(2, 5)):
        _dead_flower(surf, rng, size)
    return surf


def light_map(size: tuple[int, int], radius: int, falloff: int) -> pygame.Surface:
    """Luz del farol a multiplicar: núcleo ámbar, degradé suave y niebla fría alrededor."""
    surf = pygame.Surface(size)
    surf.fill(pal.FOG)
    center = (size[0] // 2, size[1] // 2)
    steps = max(1, falloff // 4)
    for i in range(steps, 0, -1):
        t = i / steps  # 1 = borde de la luz, 0 = luz plena
        smooth = t * t * (3 - 2 * t)
        pygame.draw.circle(
            surf, _lerp(pal.LAMP_CORE, pal.FOG, smooth), center, radius + round(falloff * t)
        )
    pygame.draw.circle(surf, pal.LAMP_CORE, center, radius)
    return surf


HURT_STEPS = 48  # anillos de la viñeta: más, degradé más suave (se arma una sola vez)
HURT_OUTER = 1.45  # radio relativo que cubre las esquinas de la pantalla
HURT_EDGE = 1.05  # radio relativo desde el que el rojo es pleno


def hurt_vignette(size: tuple[int, int], color: Color, inner: float) -> pygame.Surface:
    """Borde rojo de daño: transparente al centro y pleno en los bordes y esquinas.

    Elipses del tamaño de la pantalla de afuera hacia adentro, cada una con menos
    alfa (en SRCALPHA `draw` escribe el alfa, no mezcla). La opacidad del golpe se
    aplica por frame con `set_alpha`.
    """
    w, h = size
    surf = pygame.Surface(size, pygame.SRCALPHA)
    surf.fill((*color, 255))
    for i in range(HURT_STEPS + 1):
        k = HURT_OUTER - (HURT_OUTER - inner) * i / HURT_STEPS
        t = min(1.0, max(0.0, (k - inner) / (HURT_EDGE - inner)))
        rect = pygame.Rect(0, 0, round(w * k), round(h * k))
        rect.center = (w // 2, h // 2)
        pygame.draw.ellipse(surf, (*color, round(255 * t * t)), rect)
    return surf
