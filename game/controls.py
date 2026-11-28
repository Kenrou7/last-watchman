"""Traduce eventos de pygame en acciones sobre el estado.

Separado del loop para poder testear teclado y mouse con eventos sintéticos.
"""

import pygame

from game import config
from game.input import CHOICE_KEYS, CONFIRM_KEYS, NEXT_KEYS, PREV_KEYS, is_restart_key
from game.state import GameState
from game.ui import upgrade_card_rects


def handle_event(state: GameState, event: pygame.event.Event) -> None:
    if event.type == pygame.QUIT:
        state.quit()
        return
    if state.game_over:
        if event.type == pygame.KEYDOWN and is_restart_key(event.key):
            state.restart()
        return
    if state.choosing:
        _handle_choice(state, event)


def _handle_choice(state: GameState, event: pygame.event.Event) -> None:
    if event.type == pygame.KEYDOWN:
        if event.key in CHOICE_KEYS:
            state.choose(CHOICE_KEYS[event.key])
        elif event.key in PREV_KEYS:
            state.move_selection(-1)
        elif event.key in NEXT_KEYS:
            state.move_selection(1)
        elif event.key in CONFIRM_KEYS:
            state.choose(state.selected)
        return
    if event.type in (pygame.MOUSEMOTION, pygame.MOUSEBUTTONDOWN):
        rects = upgrade_card_rects(config.SCREEN_WIDTH, config.SCREEN_HEIGHT, len(state.offer))
        for i, rect in enumerate(rects):
            if rect.collidepoint(event.pos):
                state.selected = i
                if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                    state.choose(i)
                return
