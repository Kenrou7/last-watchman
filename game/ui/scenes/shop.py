"""Tienda: flechas o mouse eligen (filas y "Volver"), Enter o clic activan, 1-9 compran."""

import pygame

from game.core import config
from game.core.state import GameState
from game.ui.events import is_key, navigate
from game.ui.input import SHOP_BACK_KEYS, SHOP_BUY_KEYS
from game.ui.layout import shop_back_rect, shop_row_rects
from game.ui.menu import Screen
from game.ui.scene_input import SCENE_INPUT
from game.ui.shop_nav import ShopNav, back_index


def handle_shop(state: GameState, event: pygame.event.Event) -> None:
    shop = state.shop
    if is_key(event, SHOP_BACK_KEYS):
        state.close_shop()
    elif is_key(event, SHOP_BUY_KEYS) and SHOP_BUY_KEYS[event.key] < len(shop.items):
        shop.select(SHOP_BUY_KEYS[event.key])
        state.buy_permanent(shop.current)
    else:
        w, h, n = config.SCREEN_WIDTH, config.SCREEN_HEIGHT, len(shop.items)
        rects = [*shop_row_rects(w, h, n), shop_back_rect(w, h, n)]
        navigate(event, ShopNav(shop), rects, lambda i: _activate(state, i))


def _activate(state: GameState, index: int) -> None:
    if index == back_index(state.shop):
        state.close_shop()
    else:
        state.buy_permanent(state.shop.items[index])


SCENE_INPUT.register(Screen.SHOP, handle_shop)
