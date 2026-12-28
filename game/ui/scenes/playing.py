"""Partida: habilidades, consumibles y pausa; encima, la pausa, las mejoras y los carteles."""

import pygame

from game.core import config
from game.core.state import GameState
from game.ui.events import button_rects, is_dismiss, is_key, navigate
from game.ui.input import (
    CHOICE_KEYS,
    CONSUMABLE_NEXT_KEYS,
    CONSUMABLE_USE_KEYS,
    PAUSE_KEYS,
    SKILL_KEYS,
)
from game.ui.layout import upgrade_card_rects
from game.ui.menu import Screen
from game.ui.menu_items import PAUSE_MENU
from game.ui.scene_input import SCENE_INPUT


def handle_playing(state: GameState, event: pygame.event.Event) -> None:
    if state.choosing:
        _handle_choice(state, event)
    elif state.paused:
        _handle_pause(state, event)
    elif state.welcoming:
        if is_dismiss(event):
            state.dismiss_welcome()
    elif state.reading:
        if is_dismiss(event):
            state.close_page()
    else:
        _handle_play_key(state, event)


def _handle_play_key(state: GameState, event: pygame.event.Event) -> None:
    """Jugando: pausa, habilidades y consumibles."""
    if is_key(event, PAUSE_KEYS):
        state.toggle_pause()
    elif is_key(event, SKILL_KEYS):
        state.use_skill(SKILL_KEYS[event.key])
    elif is_key(event, CONSUMABLE_USE_KEYS):
        state.use_consumable()
    elif is_key(event, CONSUMABLE_NEXT_KEYS):
        state.next_consumable()


def _handle_pause(state: GameState, event: pygame.event.Event) -> None:
    if state.auto_pause.swallows(event):  # el Esc que salió de pantalla completa
        return
    if is_key(event, PAUSE_KEYS):
        state.toggle_pause()
        return
    menu = state.pause_menu
    navigate(
        event,
        menu,
        button_rects(len(menu.items)),
        lambda i: PAUSE_MENU.activate(state, menu.items[i]),
    )


def _handle_choice(state: GameState, event: pygame.event.Event) -> None:
    menu = state.active_offer
    offer = menu.offer
    if offer is None:
        return
    if is_key(event, PAUSE_KEYS):  # vuelve a la pausa: lo que falta queda pendiente
        state.close_pending()
        return
    if is_key(event, CHOICE_KEYS):
        state.choose(CHOICE_KEYS[event.key])
        return
    rects = upgrade_card_rects(config.SCREEN_WIDTH, config.SCREEN_HEIGHT, len(offer))
    navigate(event, menu, rects, state.choose)


SCENE_INPUT.register(Screen.PLAYING, handle_playing)
