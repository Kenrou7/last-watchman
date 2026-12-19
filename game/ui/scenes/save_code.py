"""Pantalla "Guardado": Esc vuelve al menú; flechas, mouse o toque eligen una opción."""

import pygame

from game.core import config
from game.core.save_transfer_view import SaveScreen
from game.core.state import GameState
from game.ui.events import is_key, navigate
from game.ui.input import MENU_KEYS
from game.ui.layout import save_code_rects
from game.ui.scene_input import SCENE_INPUT


def handle_save_code(state: GameState, event: pygame.event.Event) -> None:
    if is_key(event, MENU_KEYS):
        state.show_menu()
        return
    menu = state.save_transfer.menu
    navigate(
        event,
        menu,
        save_code_rects(config.SCREEN_WIDTH, config.SCREEN_HEIGHT, len(menu.items)),
        lambda i: state.activate_save_action(menu.items[i]),
    )


SCENE_INPUT.register(SaveScreen.SAVE_CODE, handle_save_code)
