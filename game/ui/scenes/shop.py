"""Tienda: flechas o mouse eligen, Enter o clic compran, 1-9 compran directo, Esc vuelve."""

import pygame

from game.core import config
from game.core.state import GameState
from game.ui.events import is_click, is_key, navigate
from game.ui.input import SHOP_BACK_KEYS, SHOP_BUY_KEYS
from game.ui.layout import shop_back_rect, shop_row_rects
from game.ui.menu import Screen
from game.ui.scene_input import SCENE_INPUT


def handle_shop(state: GameState, event: pygame.event.Event) -> None:
    shop = state.shop
    w, h = config.SCREEN_WIDTH, config.SCREEN_HEIGHT
    if is_key(event, SHOP_BACK_KEYS) or (
        is_click(event) and shop_back_rect(w, h, len(shop.items)).collidepoint(event.pos)
    ):
        state.close_shop()
    elif is_key(event, SHOP_BUY_KEYS) and SHOP_BUY_KEYS[event.key] < len(shop.items):
        shop.select(SHOP_BUY_KEYS[event.key])
        state.buy_permanent(shop.current)
    else:
        rects = shop_row_rects(w, h, len(shop.items))
        navigate(event, shop, rects, lambda i: state.buy_permanent(shop.items[i]))


SCENE_INPUT.register(Screen.SHOP, handle_shop)
