"""Jefes: la silueta y el color del jefe, con los accesorios de su categoría.

Siluetas comunes en game/render/art/boss_shapes.py y game/render/art/boss_beasts.py; las de
jefes especiales, en game/render/art/boss_specials.py. Super jefe: corona y un par de
alas. Mega jefe: además halo. Divinidad: dos pares de alas. Aspecto, color y
tamaño salen del `BossSpec` (game/bosses/gen.py). Se dibuja una vez por jefe
(game/render/sprites.py), nunca por frame.
"""

import math
from collections.abc import Callable

import pygame

from game.bosses import boss_defs
from game.bosses.gen import BossSpec
from game.bosses.looks import Traits
from game.core.validation import require
from game.render import palette as pal
from game.render.art import boss_beasts as beasts
from game.render.art import boss_shapes as shapes
from game.render.art import boss_specials as specials
from game.render.art.boss_parts import Body, mix
from game.render.art.common import Point, canvas, mirrored, polygon
from game.render.palette import Color

HALO_ABOVE_CROWN = 0.53  # radios entre la base de la corona y el halo
CANVAS_HALF = 1.95  # radios: entra el halo sobre la corona de la forma más alta
GOLDEN = (math.sqrt(5) - 1) / 2  # matices bien repartidos, vuelta a vuelta
MAX_TONE_MIX = 0.35

ShapeArt = Callable[[float, Color, Traits], Body]
SHAPE_ART: dict[str, ShapeArt] = {
    "wraith": shapes.wraith,
    "mummy": shapes.mummy,
    "ghoul": shapes.ghoul,
    "vampire": shapes.vampire,
    "bone_golem": beasts.bone_golem,
    "naga": beasts.naga,
    "ooze": beasts.ooze,
    "dracolich": specials.dracolich,
    "death_knight": specials.death_knight,
    "archlich": specials.archlich,
}
require(
    set(SHAPE_ART) == {*boss_defs.BOSS_SHAPES, *boss_defs.SPECIAL_SHAPES},
    "jefes",
    "cada silueta de BOSS_SHAPES y SPECIAL_SHAPES necesita su dibujo (y viceversa)",
)


def boss_art(spec: BossSpec) -> pygame.Surface:
    r, tier, look = spec.radius, spec.tier, spec.look
    body = SHAPE_ART[look.shape](r, tone_color(spec.color, look.tone), look.traits)
    surf, c = canvas(r * CANVAS_HALF)
    if tier.halo:
        _halo(surf, c, r, c + (body.crown_y - HALO_ABOVE_CROWN) * r)
    for pair in range(tier.wings):
        _wings(surf, c, r, pair)
    surf.blit(body.surface, body.surface.get_rect(center=(round(c), round(c))))
    if tier.crown:
        _crown(surf, c, r, c + body.crown_y * r)
    return surf


def tone_color(color: Color, tone: int) -> Color:
    """Color del jefe corrido hacia el verde espectral según su vuelta (0 = sin cambio)."""
    if tone == 0:
        return color
    return mix(color, pal.SPECTRAL, ((tone * GOLDEN) % 1) * MAX_TONE_MIX + 0.02)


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


# --- Peligros de los patrones (game/bosses/patterns.py) ------------------------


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


MARKER_PEAK = 232  # canal más alto del color del indicador: se ve sobre la niebla


def marker_color(spec: BossSpec) -> Color:
    """Color del jefe aclarado: mismo matiz, lo bastante brillante para leerse en la oscuridad."""
    color = tone_color(spec.color, spec.look.tone)
    scale = MARKER_PEAK / max(1, *color)
    return (
        min(255, round(color[0] * scale)),
        min(255, round(color[1] * scale)),
        min(255, round(color[2] * scale)),
    )


def boss_arrow(size: float, color: Color) -> pygame.Surface:
    """Flecha del borde, apuntando a la derecha: punta de runa con un brillo tenue detrás."""
    surf, c = canvas(size * 1.6)
    for i in range(4):
        pygame.draw.circle(
            surf, (*color, 14 + 12 * i), (round(c), round(c)), round(size * (1.5 - 0.2 * i))
        )
    tip = [
        (c + size, c),
        (c - 0.75 * size, c - 0.6 * size),
        (c - 0.35 * size, c),
        (c - 0.75 * size, c + 0.6 * size),
    ]
    polygon(surf, color, tip)
    return surf


def boss_aura(radius: float, color: Color) -> pygame.Surface:
    """Aura del jefe en la niebla: un anillo difuso alrededor de su silueta, hueco al centro."""
    surf, c = canvas(radius * 1.6)
    center = (round(c), round(c))
    for i in range(6):  # de afuera hacia adentro, cada vez más opaco
        pygame.draw.circle(surf, (*color, 10 + 8 * i), center, round(radius * (1.55 - 0.08 * i)))
    pygame.draw.circle(surf, (*color, 18), center, round(radius * 1.05))
    return surf
