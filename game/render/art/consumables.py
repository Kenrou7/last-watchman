"""Sprites de los consumibles (en el piso y en el HUD) y del cofre.

Cada consumible es una función `(radio) -> Surface` en CONSUMABLE_ART, una por id de
game/items/consumable_defs.py (se valida al importar). Se arman una vez por tamaño
(game/render/sprites.py) y por frame solo se blitean.
"""

from collections.abc import Callable

import pygame

from game.core.validation import require
from game.items.consumable_defs import CONSUMABLE_DEFS
from game.render import palette as pal
from game.render.art.common import canvas, circle, ellipse, line, polygon


def _glow(surf: pygame.Surface, c: float, radius: float, color: pal.Color) -> None:
    """Resplandor tenue detrás: se distingue de las gemas y del suelo."""
    pygame.draw.circle(surf, (*color, 60), (round(c), round(c)), round(radius * 1.45))


def flare(r: float) -> pygame.Surface:
    """Bengala: tubo rojo con la chispa encendida arriba."""
    surf, c = canvas(r * 1.5)
    _glow(surf, c, r, pal.FLARE)
    body = [
        (c - 0.35 * r, c + 0.9 * r),
        (c - 0.35 * r, c - 0.3 * r),
        (c + 0.35 * r, c - 0.3 * r),
        (c + 0.35 * r, c + 0.9 * r),
    ]
    polygon(surf, pal.FLARE, body)
    circle(surf, pal.LAMP_HOT, (c, c - 0.6 * r), 0.4 * r)
    return surf


def holy_water(r: float) -> pygame.Surface:
    """Agua bendita: frasco celeste con tapón."""
    surf, c = canvas(r * 1.5)
    _glow(surf, c, r, pal.HOLY_WATER)
    ellipse(surf, pal.HOLY_WATER, (c, c + 0.2 * r), (1.5 * r, 1.6 * r))
    cap = [
        (c - 0.3 * r, c - 0.9 * r),
        (c + 0.3 * r, c - 0.9 * r),
        (c + 0.3 * r, c - 0.4 * r),
        (c - 0.3 * r, c - 0.4 * r),
    ]
    polygon(surf, pal.BONE, cap)
    return surf


def oil(r: float) -> pygame.Surface:
    """Frasco de aceite: botella marrón con la mecha."""
    surf, c = canvas(r * 1.5)
    _glow(surf, c, r, pal.OIL_ICON)
    ellipse(surf, pal.OIL_FLASK, (c, c + 0.25 * r), (1.5 * r, 1.5 * r))
    line(surf, pal.OIL_FLASK, (c, c - 0.5 * r), (c, c - 1.0 * r), 3)
    circle(surf, pal.OIL_ICON, (c, c - 1.05 * r), 0.3 * r, outline=False)
    return surf


def tonic(r: float) -> pygame.Surface:
    """Tónico: ampolla rosa con una cruz clara."""
    surf, c = canvas(r * 1.5)
    _glow(surf, c, r, pal.TONIC)
    ellipse(surf, pal.TONIC, (c, c + 0.2 * r), (1.5 * r, 1.7 * r))
    line(surf, pal.BONE, (c - 0.35 * r, c + 0.2 * r), (c + 0.35 * r, c + 0.2 * r), 2)
    line(surf, pal.BONE, (c, c - 0.15 * r), (c, c + 0.55 * r), 2)
    return surf


CONSUMABLE_ART: dict[str, Callable[[float], pygame.Surface]] = {
    "flare": flare,
    "holy_water": holy_water,
    "oil": oil,
    "tonic": tonic,
}
_missing = set(CONSUMABLE_DEFS) - set(CONSUMABLE_ART)
require(not _missing, "art.consumables.CONSUMABLE_ART", f"faltan dibujos para {sorted(_missing)}")


def chest(r: float) -> pygame.Surface:
    """Cofre: caja de madera con tapa y herraje dorado."""
    surf, c = canvas(r * 1.2)
    box = pygame.Rect(0, 0, round(2 * r), round(1.5 * r))
    box.center = (round(c), round(c + 0.2 * r))
    pygame.draw.rect(surf, pal.OUTLINE, box.inflate(4, 4), border_radius=3)
    pygame.draw.rect(surf, pal.CHEST_WOOD, box, border_radius=3)
    lid = pygame.Rect(box.x, box.y, box.width, round(0.6 * r))
    pygame.draw.rect(surf, pal.CHEST_WOOD_LIGHT, lid, border_radius=3)
    line(surf, pal.GOLD, (box.x, lid.bottom), (box.right - 1, lid.bottom), 2)
    clasp = pygame.Rect(0, 0, round(0.4 * r), round(0.5 * r))
    clasp.center = (round(c), lid.bottom)
    pygame.draw.rect(surf, pal.GOLD, clasp)
    return surf
