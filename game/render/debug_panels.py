"""Dibujado de los paneles de datos del modo debug (contenido en game/core/debug_panels.py)."""

import pygame

from game.core.debug import Panel
from game.core.debug_panels import panel_content
from game.core.state import GameState
from game.render import palette as pal

MARGIN = 12
PAD = 8
BACKGROUND = (10, 10, 20, 170)  # fondo oscuro semitransparente


def draw_debug_panels(screen: pygame.Surface, state: GameState, font: pygame.font.Font) -> None:
    """Los paneles prendidos, apilados en la esquina de arriba a la derecha."""
    line_h = font.get_linesize()
    y = MARGIN
    for panel in Panel:  # orden fijo, no el de prendido
        if panel not in state.debug.panels:
            continue
        content = panel_content(state, panel)
        texts = [(content.title, pal.ACCENT), *((line, pal.TEXT) for line in content.lines)]
        surfaces = [font.render(text, True, color) for text, color in texts]
        w = max(s.get_width() for s in surfaces) + 2 * PAD
        h = line_h * len(surfaces) + 2 * PAD
        box = pygame.Surface((w, h), pygame.SRCALPHA)
        box.fill(BACKGROUND)
        for i, surf in enumerate(surfaces):
            box.blit(surf, (PAD, PAD + i * line_h))
        screen.blit(box, (screen.get_width() - MARGIN - w, y))
        y += h + MARGIN
