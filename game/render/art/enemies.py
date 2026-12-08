"""Siluetas de los enemigos, dibujadas a partir del radio de colisión y del color del tipo.

Cada función devuelve una superficie nueva con la figura centrada; `ENEMY_ART`
las registra por el nombre que usa `EnemyDef.sprite`. Se llaman una vez por
tipo al arrancar (game/render/sprites.py), nunca por frame.
"""

import math
from collections.abc import Callable

import pygame

from game.render import palette as pal
from game.render.art.common import canvas, circle, ellipse, line, mirrored, polygon
from game.render.palette import Color

EnemyArt = Callable[[float, Color], pygame.Surface]


def skeleton(r: float, bone: Color) -> pygame.Surface:
    """Esqueleto: cráneo grande sobre costillar, brazos caídos."""
    surf, c = canvas(r * 1.25)
    for side in (-1, 1):  # brazos
        line(
            surf,
            pal.OUTLINE,
            (c + side * 0.5 * r, c + 0.1 * r),
            (c + side * 1.0 * r, c + 0.8 * r),
            5,
        )
        line(surf, bone, (c + side * 0.5 * r, c + 0.1 * r), (c + side * 1.0 * r, c + 0.8 * r), 2)
    ellipse(surf, pal.BONE_SHADE, (c, c + 0.45 * r), (1.3 * r, 1.1 * r))
    line(surf, pal.OUTLINE, (c, c + 0.05 * r), (c, c + 0.95 * r), 2)  # columna
    for dy in (0.3, 0.55, 0.8):  # costillas
        line(surf, pal.OUTLINE, (c - 0.45 * r, c + dy * r), (c + 0.45 * r, c + dy * r), 1)
    circle(surf, bone, (c, c - 0.35 * r), 0.62 * r)  # cráneo
    for side in (-1, 1):
        circle(surf, pal.OUTLINE, (c + side * 0.26 * r, c - 0.4 * r), 0.18 * r, outline=False)
        circle(surf, pal.SPECTRAL, (c + side * 0.26 * r, c - 0.4 * r), 1, outline=False)
    line(
        surf, pal.OUTLINE, (c - 0.25 * r, c + 0.02 * r), (c + 0.25 * r, c + 0.02 * r), 2
    )  # dientes
    return surf


def archer(r: float, bone: Color) -> pygame.Surface:
    """Arquero esqueleto: el esqueleto con un arco tensado a un costado."""
    surf = skeleton(r, bone)
    c = surf.get_width() / 2
    bow = pygame.Rect(0, 0, round(0.8 * r), round(1.7 * r))
    bow.center = (round(c + 0.55 * r), round(c + 0.1 * r))
    arc = (-math.pi / 2, math.pi / 2)
    pygame.draw.arc(surf, pal.OUTLINE, bow.inflate(4, 4), *arc, 5)
    pygame.draw.arc(surf, pal.GOLEM_STONE, bow, *arc, 2)
    line(surf, pal.SPECTRAL, (bow.centerx, bow.top + 2), (bow.centerx, bow.bottom - 2), 1)  # cuerda
    return surf


def bat(r: float, body: Color) -> pygame.Surface:
    """Murciélago: alas festoneadas abiertas, cuerpo chico, ojos espectrales."""
    surf, c = canvas(r * 1.75)
    wing = [
        (c - 0.2 * r, c - 0.3 * r),
        (c - 1.55 * r, c - 0.75 * r),
        (c - 1.3 * r, c + 0.25 * r),
        (c - 0.95 * r, c + 0.0 * r),
        (c - 0.7 * r, c + 0.5 * r),
        (c - 0.4 * r, c + 0.15 * r),
        (c - 0.1 * r, c + 0.4 * r),
    ]
    polygon(surf, pal.BAT_WING, wing)
    polygon(surf, pal.BAT_WING, mirrored(wing, c))
    for side in (-1, 1):  # orejas
        polygon(
            surf,
            body,
            [
                (c + side * 0.15 * r, c - 0.55 * r),
                (c + side * 0.45 * r, c - 1.0 * r),
                (c + side * 0.45 * r, c - 0.4 * r),
            ],
        )
    ellipse(surf, body, (c, c), (0.95 * r, 1.25 * r))
    for side in (-1, 1):
        circle(
            surf,
            pal.SPECTRAL,
            (c + side * 0.18 * r, c - 0.2 * r),
            max(1.0, 0.12 * r),
            outline=False,
        )
    return surf


def wolf(r: float, fur: Color) -> pygame.Surface:
    """Lobo espectral: cuerpo bajo y alargado de perfil, cola baja, orejas en punta."""
    surf, c = canvas(r * 1.6)
    tail = [(c - 0.8 * r, c - 0.1 * r), (c - 1.5 * r, c + 0.35 * r), (c - 0.75 * r, c + 0.2 * r)]
    polygon(surf, pal.WOLF_DARK, tail)
    for dx in (-0.55, -0.25, 0.35, 0.65):  # patas
        line(surf, pal.OUTLINE, (c + dx * r, c + 0.2 * r), (c + dx * r, c + 0.85 * r), 5)
        line(surf, pal.WOLF_DARK, (c + dx * r, c + 0.2 * r), (c + dx * r, c + 0.85 * r), 2)
    ellipse(surf, fur, (c - 0.05 * r, c + 0.1 * r), (1.8 * r, 0.85 * r))  # cuerpo
    head = [
        (c + 0.55 * r, c - 0.45 * r),
        (c + 0.75 * r, c - 0.95 * r),  # oreja
        (c + 0.95 * r, c - 0.5 * r),
        (c + 1.5 * r, c - 0.2 * r),  # hocico
        (c + 1.0 * r, c + 0.15 * r),
        (c + 0.6 * r, c + 0.1 * r),
    ]
    polygon(surf, fur, head)
    circle(surf, pal.SPECTRAL, (c + 1.0 * r, c - 0.3 * r), max(1.5, 0.12 * r), outline=False)
    return surf


def _tombstone(
    surf: pygame.Surface, color: Color, center: tuple[float, float], w: float, h: float
) -> None:
    """Lápida de frente: rectángulo con remate redondo, con contorno."""
    cx, cy = center
    top = cy - h / 2 + w / 2
    body = pygame.Rect(0, 0, round(w), round(cy + h / 2 - top))
    body.midtop = (round(cx), round(top))
    pygame.draw.rect(surf, pal.OUTLINE, body.inflate(4, 4))
    circle(surf, color, (cx, top), w / 2)
    pygame.draw.rect(surf, color, body)


def golem(r: float, stone: Color) -> pygame.Surface:
    """Gólem de lápidas: lápida grande como torso, dos chicas de hombros, ojos verdes."""
    surf, c = canvas(r * 1.2)
    for side in (-1, 1):
        _tombstone(surf, pal.STONE_DARK, (c + side * 0.78 * r, c + 0.2 * r), 0.5 * r, 0.95 * r)
    _tombstone(surf, stone, (c, c + 0.05 * r), 1.15 * r, 1.85 * r)
    for side in (-1, 1):
        line(
            surf,
            pal.SPECTRAL,
            (c + side * 0.38 * r, c - 0.35 * r),
            (c + side * 0.14 * r, c - 0.3 * r),
            3,
        )
    crack = [
        (c - 0.1 * r, c + 0.05 * r),
        (c + 0.08 * r, c + 0.3 * r),
        (c - 0.06 * r, c + 0.5 * r),
        (c + 0.1 * r, c + 0.75 * r),
    ]
    for a, b in zip(crack, crack[1:], strict=False):
        line(surf, pal.STONE_DARK, a, b, 2)
    ellipse(
        surf, pal.GRASS, (c - 0.3 * r, c + 0.88 * r), (0.5 * r, 0.18 * r), outline=False
    )  # musgo
    return surf


ENEMY_ART: dict[str, EnemyArt] = {
    "skeleton": skeleton,
    "archer": archer,
    "bat": bat,
    "wolf": wolf,
    "golem": golem,
}
