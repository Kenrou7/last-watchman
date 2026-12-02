"""Dibujado del indicador del modo debug (game/debug.py) y de su lista de teclas."""

import pygame

from game import palette as pal
from game.debug import DebugState
from game.input import CHEAT_KEYS

HELP_EXTRA = (
    "F1: salir del modo debug",
    "Flechas: moverse (WASD no mueve)",
    "Menú: flechas < > nivel de inicio (Shift: de a 10)",
)


def help_lines() -> list[str]:
    """Una línea por truco ("I: invulnerable"), del mapa de teclas, más los controles fijos."""
    cheats = [f"{pygame.key.name(k).upper()}: {c.value}" for k, c in CHEAT_KEYS.items()]
    return [*cheats, *HELP_EXTRA]


def draw_debug(screen: pygame.Surface, debug: DebugState, font: pygame.font.Font) -> None:
    """Esquina de abajo a la izquierda: estado y, con F2, las teclas."""
    lines = [debug.status(), *(help_lines() if debug.show_help else ())]
    x, line_h = 12, font.get_linesize()
    y = screen.get_height() - 12 - line_h * len(lines)
    for i, text in enumerate(lines):
        color = pal.ACCENT if i == 0 else pal.TEXT
        screen.blit(font.render(text, True, color), (x, y + i * line_h))
