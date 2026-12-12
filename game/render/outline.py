"""Texto con contorno oscuro para lo que se dibuja sobre el mundo o el fondo.

Sin contorno, un texto claro sobre piedra clara (lápidas, muros) pierde el contraste;
el contorno `OUTLINE` lo garantiza sin importar qué haya detrás. Renderizar texto es
caro en el navegador, así que `OutlinedTextCache` lo arma una sola vez y solo lo
vuelve a armar cuando cambia el texto o el color.
"""

import pygame

from game.render import palette as pal
from game.render import render_config

# Desplazamientos del anillo de contorno: todos los puntos a distancia <= width del
# centro. Se calcula una vez por ancho, no por frame.
_RING_CACHE: dict[int, list[tuple[int, int]]] = {}


def _ring(width: int) -> list[tuple[int, int]]:
    offsets = _RING_CACHE.get(width)
    if offsets is None:
        offsets = [
            (dx, dy)
            for dx in range(-width, width + 1)
            for dy in range(-width, width + 1)
            if (dx, dy) != (0, 0) and dx * dx + dy * dy <= width * width + 1
        ]
        _RING_CACHE[width] = offsets
    return offsets


def outlined(
    font: pygame.font.Font,
    text: str,
    color: pal.Color,
    width: int = render_config.TEXT_OUTLINE_W,
) -> pygame.Surface:
    """El texto en `color` con un contorno `OUTLINE` de `width` px.

    La superficie es `2 * width` px más grande en cada eje que el texto liso: para
    ubicarla sin correr las letras, usar `outlined_rect`.
    """
    glyphs = font.render(text, True, color)
    shadow = font.render(text, True, pal.OUTLINE)
    w, h = glyphs.get_size()
    surf = pygame.Surface((w + 2 * width, h + 2 * width), pygame.SRCALPHA)
    for dx, dy in _ring(width):
        surf.blit(shadow, (width + dx, width + dy))
    surf.blit(glyphs, (width, width))
    return surf


def outlined_rect(
    surf: pygame.Surface,
    width: int = render_config.TEXT_OUTLINE_W,
    **anchor: tuple[int, int] | int,
) -> pygame.Rect:
    """Rect de una superficie con contorno, anclado por las letras y no por el borde.

    `outlined_rect(s, topright=(w - 12, 14))` deja las letras donde las dejaba el texto
    sin contorno; el contorno sobresale `width` px alrededor.
    """
    rect = surf.get_rect().inflate(-2 * width, -2 * width)
    for name, value in anchor.items():
        setattr(rect, name, value)
    return rect.inflate(2 * width, 2 * width)


class OutlinedTextCache:
    """Textos con contorno ya armados, uno por "slot" (hp, monedas, timer...).

    El HUD se dibuja cada frame pero casi siempre dice lo mismo: se guarda la
    superficie de cada slot y solo se vuelve a renderizar si cambió el texto o el color.
    """

    def __init__(self, font: pygame.font.Font, width: int = render_config.TEXT_OUTLINE_W) -> None:
        self.font = font
        self.width = width
        self._slots: dict[str, tuple[str, pal.Color, pygame.Surface]] = {}

    def get(self, slot: str, text: str, color: pal.Color) -> pygame.Surface:
        """La superficie del slot; se re-renderiza solo si cambió `text` o `color`."""
        cached = self._slots.get(slot)
        if cached is not None and cached[0] == text and cached[1] == color:
            return cached[2]
        surf = outlined(self.font, text, color, self.width)
        self._slots[slot] = (text, color, surf)
        return surf

    def rect(self, surf: pygame.Surface, **anchor: tuple[int, int] | int) -> pygame.Rect:
        """`outlined_rect` con el ancho de contorno de este caché."""
        return outlined_rect(surf, self.width, **anchor)
