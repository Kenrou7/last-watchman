"""Traduce eventos de pygame en acciones sobre el estado.

Separado del loop para poder testear teclado y mouse con eventos sintéticos.
"""

from collections.abc import Callable

import pygame

from game import config
from game.input import (
    CHOICE_KEYS,
    CONFIRM_KEYS,
    NEXT_KEYS,
    PREV_KEYS,
    SHOP_BACK_KEYS,
    SHOP_BUY_KEYS,
    SHOP_KEYS,
    is_restart_key,
)
from game.state import GameState
from game.ui import shop_row_rects, upgrade_card_rects

MOUSE_EVENTS = (pygame.MOUSEMOTION, pygame.MOUSEBUTTONDOWN)


def handle_event(state: GameState, event: pygame.event.Event) -> None:
    if event.type == pygame.QUIT:
        state.quit()
        return
    if state.game_over:
        if state.shop.open:
            _handle_shop(state, event)
        elif event.type == pygame.KEYDOWN and event.key in SHOP_KEYS:
            state.shop.show()
        elif event.type == pygame.KEYDOWN and is_restart_key(event.key):
            state.restart()
        return
    if state.choosing:
        _handle_choice(state, event)


def _handle_menu_mouse(
    event: pygame.event.Event,
    rects: list[pygame.Rect],
    select: Callable[[int], None],
    activate: Callable[[int], object],
) -> None:
    """Pasar el mouse por una opción la selecciona; clic izquierdo la activa."""
    for i, rect in enumerate(rects):
        if rect.collidepoint(event.pos):
            select(i)
            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                activate(i)
            return


# --- Tienda ------------------------------------------------------------------


def _handle_shop(state: GameState, event: pygame.event.Event) -> None:
    shop = state.shop
    if event.type in MOUSE_EVENTS:
        rects = shop_row_rects(config.SCREEN_WIDTH, config.SCREEN_HEIGHT, len(shop.items))
        _handle_menu_mouse(event, rects, shop.select, _shop_buyer(state))
    elif event.type == pygame.KEYDOWN:
        _handle_shop_key(state, event.key)


def _shop_buyer(state: GameState) -> Callable[[int], bool]:
    return lambda i: state.buy_permanent(state.shop.items[i])


def _handle_shop_key(state: GameState, key: int) -> None:
    shop = state.shop
    if key in SHOP_BACK_KEYS:
        shop.close()
    elif key in SHOP_BUY_KEYS and SHOP_BUY_KEYS[key] < len(shop.items):
        shop.select(SHOP_BUY_KEYS[key])
        state.buy_permanent(shop.items[shop.selected])
    elif key in PREV_KEYS:
        shop.move_selection(-1)
    elif key in NEXT_KEYS:
        shop.move_selection(1)
    elif key in CONFIRM_KEYS:
        state.buy_permanent(shop.items[shop.selected])


# --- Mejoras al subir de nivel -----------------------------------------------


def _handle_choice(state: GameState, event: pygame.event.Event) -> None:
    if event.type == pygame.KEYDOWN:
        _handle_choice_key(state, event.key)
    elif event.type in MOUSE_EVENTS and state.upgrades.offer is not None:
        n = len(state.upgrades.offer)
        rects = upgrade_card_rects(config.SCREEN_WIDTH, config.SCREEN_HEIGHT, n)
        _handle_menu_mouse(event, rects, state.upgrades.select, state.choose)


def _handle_choice_key(state: GameState, key: int) -> None:
    if key in CHOICE_KEYS:
        state.choose(CHOICE_KEYS[key])
    elif key in PREV_KEYS:
        state.move_selection(-1)
    elif key in NEXT_KEYS:
        state.move_selection(1)
    elif key in CONFIRM_KEYS:
        state.choose(state.upgrades.selected)
