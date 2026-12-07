"""Menú de inicio: flechas, mouse o toque eligen; T abre la tienda e I cambia el idioma."""

import pygame

from game.core import config
from game.core.state import GameState
from game.ui.events import is_key, navigate
from game.ui.input import LANGUAGE_KEYS, SHOP_KEYS
from game.ui.layout import main_menu_rects
from game.ui.menu import Screen
from game.ui.menu_items import MAIN_MENU
from game.ui.scene_input import SCENE_INPUT


def handle_main_menu(state: GameState, event: pygame.event.Event) -> None:
    if is_key(event, SHOP_KEYS):
        state.open_shop()
        return
    if is_key(event, LANGUAGE_KEYS):
        state.cycle_language()
        return
    menu = state.main_menu
    navigate(
        event,
        menu,
        main_menu_rects(config.SCREEN_WIDTH, config.SCREEN_HEIGHT, len(menu.items)),
        lambda i: MAIN_MENU.activate(state, menu.items[i]),
    )


SCENE_INPUT.register(Screen.MENU, handle_main_menu)
