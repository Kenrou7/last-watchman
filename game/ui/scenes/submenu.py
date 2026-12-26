"""Submenús del menú de inicio (Historia, Opciones): flechas, mouse o toque eligen;
Esc, Retroceso o "Volver" vuelven al menú de inicio."""

import pygame

from game.core import config
from game.core.state import GameState
from game.ui.events import is_key, navigate
from game.ui.input import SUBMENU_BACK_KEYS
from game.ui.layout import main_menu_rects
from game.ui.scene_input import SCENE_INPUT
from game.ui.submenu_view import SubmenuScreen


def handle_submenu(state: GameState, event: pygame.event.Event) -> None:
    if is_key(event, SUBMENU_BACK_KEYS):
        state.close_submenu()
        return
    menu = state.submenu_menu
    navigate(
        event,
        menu,
        main_menu_rects(config.SCREEN_WIDTH, config.SCREEN_HEIGHT, len(menu.items)),
        state.activate_submenu,
    )


SCENE_INPUT.register(SubmenuScreen.SUBMENU, handle_submenu)
