""" "Caíste": durante la cuenta, Esc va al menú, T a la tienda y R/Enter sigue ya."""

import pygame

from game.core import config
from game.core.state import GameState
from game.ui import ui_config
from game.ui.events import is_click, is_key
from game.ui.input import MENU_KEYS, SHOP_KEYS, is_restart_key
from game.ui.menu import Screen
from game.ui.scene_input import SCENE_INPUT


def handle_game_over(state: GameState, event: pygame.event.Event) -> None:
    if is_key(event, SHOP_KEYS):
        state.open_shop()
    elif is_key(event, MENU_KEYS):
        state.show_menu()
    elif (event.type == pygame.KEYDOWN and is_restart_key(event.key)) or (
        is_click(event)
        and state.restart_timer <= config.RESTART_DELAY - ui_config.GAME_OVER_TAP_GRACE
    ):
        state.continue_run()  # al morir se guardó el progreso: se sigue desde el punto de guardado


SCENE_INPUT.register(Screen.GAME_OVER, handle_game_over)
