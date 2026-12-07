"""Intro, final y libro de guardia: cualquier tecla o clic saltea; el libro se hojea."""

import pygame

from game.core.state import GameState
from game.ui.events import is_click, is_key
from game.ui.input import MENU_KEYS, NEXT_KEYS, PREV_KEYS
from game.ui.menu import Screen
from game.ui.scene_input import SCENE_INPUT


def handle_intro(state: GameState, event: pygame.event.Event) -> None:
    """Cualquier tecla o clic saltea la intro."""
    if event.type in (pygame.KEYDOWN, pygame.MOUSEBUTTONDOWN):
        state.skip_intro()


def handle_finale(state: GameState, event: pygame.event.Event) -> None:
    """Cualquier tecla o clic saltea el final: la partida sigue."""
    if event.type in (pygame.KEYDOWN, pygame.MOUSEBUTTONDOWN):
        state.skip_finale()


def handle_book(state: GameState, event: pygame.event.Event) -> None:
    """Libro de guardia: flechas hojean, Esc vuelve al menú. El clic (o toque) pasa a la
    siguiente y en la última vuelve al menú: en el celular no hay Esc."""
    book = state.book
    if is_key(event, MENU_KEYS):
        state.show_menu()
    elif is_key(event, PREV_KEYS):
        book.move_selection(-1)
    elif is_key(event, NEXT_KEYS):
        book.move_selection(1)
    elif is_click(event):
        if book.selected == len(book.items) - 1:
            state.show_menu()
        else:
            book.move_selection(1)


SCENE_INPUT.register(Screen.INTRO, handle_intro)
SCENE_INPUT.register(Screen.FINALE, handle_finale)
SCENE_INPUT.register(Screen.BOOK, handle_book)
