"""Pantalla del permiso de métricas: flechas, mouse o toque eligen; Esc sale sin responder."""

import pygame

from game.core import config
from game.core.state import GameState
from game.telemetry.consent_view import ConsentScreen
from game.ui.events import is_key, navigate
from game.ui.input import MENU_KEYS
from game.ui.layout import consent_rects
from game.ui.scene_input import SCENE_INPUT


def handle_consent(state: GameState, event: pygame.event.Event) -> None:
    if is_key(event, MENU_KEYS):
        state.dismiss_consent()
        return
    menu = state.consent_menu
    navigate(
        event,
        menu,
        consent_rects(config.SCREEN_WIDTH, config.SCREEN_HEIGHT, len(menu.items)),
        lambda i: state.answer_consent(menu.items[i]),
    )


SCENE_INPUT.register(ConsentScreen.ASK, handle_consent)
