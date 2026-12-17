"""Intro, final y libro de guardia.

Intro y final: los primeros segundos no hacen nada; después S los saltea y Enter,
Espacio o clic pasan al cuadro siguiente. El libro se hojea.
"""

from collections.abc import Callable

import pygame

from game.core.state import GameState
from game.story.intro import Intro
from game.ui.events import is_click, is_dismiss, is_key
from game.ui.input import MENU_KEYS, NEXT_KEYS, PREV_KEYS, SKIP_STORY_KEYS
from game.ui.menu import Screen
from game.ui.scene_input import SCENE_INPUT


def _story_input(
    intro: Intro, event: pygame.event.Event, skip: Callable[[], None], advance: Callable[[], None]
) -> None:
    """Bloqueada, nada; después S saltea y Enter, Espacio o clic avanzan. Otras teclas, nada."""
    if not intro.can_skip:
        return
    if is_key(event, SKIP_STORY_KEYS):
        skip()
    elif is_dismiss(event):
        advance()


def handle_intro(state: GameState, event: pygame.event.Event) -> None:
    """Saltear lleva al menú."""
    _story_input(state.intro, event, state.skip_intro, state.advance_intro)


def handle_finale(state: GameState, event: pygame.event.Event) -> None:
    """Saltear o terminar el final: la partida sigue."""
    _story_input(state.finale, event, state.skip_finale, state.advance_finale)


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
