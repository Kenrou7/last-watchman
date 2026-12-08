"""Teclado, mouse y toques con un cartel del tutorial en pantalla.

Los carteles que piden una acción ("Poné pausa con Esc") dejan pasar la entrada a
la pantalla de abajo; los demás se quedan con todo: la partida está frenada.
"""

import pygame

from game.core import config
from game.core.state import GameState
from game.ui.events import is_key
from game.ui.input import CONFIRM_KEYS, SKIP_TUTORIAL_KEYS
from game.ui.touch import tutorial_skip_rect


def handle_tutorial_event(state: GameState, event: pygame.event.Event) -> bool:
    """S lo saltea y Enter, Espacio o clic siguen. True si usó el evento."""
    step = state.tutorial_step
    if step is None:
        return False
    if is_key(event, SKIP_TUTORIAL_KEYS):
        state.skip_tutorial()
        return True
    if step.action is not None:
        return False
    if is_key(event, CONFIRM_KEYS) or (event.type == pygame.MOUSEBUTTONDOWN and event.button == 1):
        state.advance_tutorial()
    return True


def tutorial_tap(state: GameState, pos: tuple[float, float]) -> bool:
    """Con un cartel: su botón lo saltea y, si no pide una acción, tocar sigue. True si lo usó."""
    step = state.tutorial_step
    if step is None:
        return False
    if tutorial_skip_rect(config.SCREEN_HEIGHT).collidepoint(pos):
        state.skip_tutorial()
        return True
    if step.action is not None:
        return False  # "Tocá el botón de pausa": el toque va a la pantalla de abajo
    state.advance_tutorial()
    return True
