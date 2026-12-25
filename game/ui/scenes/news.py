"""Pantalla "Novedades": Esc, Enter o "Volver" vuelven al menú; flechas, rueda y dedo recorren."""

import pygame

from game.core import config
from game.core.state import GameState
from game.news.news_view import NewsScreen
from game.ui import ui_config
from game.ui.events import is_click
from game.ui.input import CONFIRM_KEYS, MENU_KEYS
from game.ui.layout import news_back_rect
from game.ui.scene_input import SCENE_INPUT

LINE_KEYS = {pygame.K_UP: -1, pygame.K_DOWN: 1}  # líneas por tecla
PAGE_KEYS = {pygame.K_PAGEUP: -1, pygame.K_PAGEDOWN: 1}  # páginas por tecla


def _drag(state: GameState, pixels: float) -> None:
    """Arrastrar el contenido hacia arriba lo recorre hacia abajo; se suma de a líneas."""
    view = state.news_view
    view.drag -= pixels
    lines = int(view.drag / ui_config.NEWS_LINE_H)
    if lines:
        view.drag -= lines * ui_config.NEWS_LINE_H
        state.scroll_news(lines)


def handle_news(state: GameState, event: pygame.event.Event) -> None:
    if event.type == pygame.KEYDOWN:
        if event.key in MENU_KEYS or event.key in CONFIRM_KEYS:
            state.show_menu()
        elif event.key in LINE_KEYS:
            state.scroll_news(LINE_KEYS[event.key])
        elif event.key in PAGE_KEYS:
            state.scroll_news(PAGE_KEYS[event.key] * (ui_config.NEWS_VISIBLE_LINES - 1))
    elif event.type == pygame.MOUSEWHEEL:
        state.scroll_news(-event.y * ui_config.NEWS_WHEEL_LINES)
    elif event.type == pygame.MOUSEBUTTONDOWN:
        state.news_view.drag = 0.0  # empieza un arrastre nuevo
        if is_click(event) and news_back_rect(config.SCREEN_WIDTH).collidepoint(event.pos):
            state.show_menu()
    elif event.type == pygame.MOUSEMOTION and getattr(event, "buttons", (0,))[0]:
        _drag(state, event.rel[1])
    elif event.type == pygame.FINGERMOTION:
        _drag(state, event.dy * config.SCREEN_HEIGHT)


SCENE_INPUT.register(NewsScreen.NEWS, handle_news)
