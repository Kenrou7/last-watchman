""" "¿Partida nueva?": Esc o Cancelar vuelven al menú sin borrar nada."""

import pygame

from game.core.state import GameState
from game.ui.events import button_rects, is_key, navigate
from game.ui.input import MENU_KEYS
from game.ui.menu import Screen
from game.ui.menu_items import CONFIRM_MENU
from game.ui.scene_input import SCENE_INPUT


def handle_confirm_new(state: GameState, event: pygame.event.Event) -> None:
    if is_key(event, MENU_KEYS):
        state.show_menu()
        return
    menu = state.confirm_menu
    navigate(
        event,
        menu,
        button_rects(len(menu.items)),
        lambda i: CONFIRM_MENU.activate(state, menu.items[i]),
    )


SCENE_INPUT.register(Screen.CONFIRM_NEW, handle_confirm_new)
