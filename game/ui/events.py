"""Ayudas para leer eventos de pygame en las pantallas: teclas, clics y menús."""

from collections.abc import Callable, Container
from typing import Protocol

import pygame

from game.core import config
from game.ui.input import CONFIRM_KEYS, NEXT_KEYS, PREV_KEYS
from game.ui.layout import menu_button_rects

MOUSE_EVENTS = (pygame.MOUSEMOTION, pygame.MOUSEBUTTONDOWN)
ALL_MOUSE_EVENTS = (*MOUSE_EVENTS, pygame.MOUSEBUTTONUP, pygame.MOUSEWHEEL)
FINGER_EVENTS = (pygame.FINGERDOWN, pygame.FINGERMOTION, pygame.FINGERUP)


class Navigable(Protocol):
    """Menú con una opción elegida (Selection, LevelUpChoices)."""

    @property
    def selected(self) -> int: ...

    def select(self, index: int) -> None: ...

    def move_selection(self, delta: int) -> None: ...


def navigate(
    event: pygame.event.Event,
    menu: Navigable,
    rects: list[pygame.Rect],
    activate: Callable[[int], object],
) -> None:
    """Flechas mueven y Enter activa; pasar el mouse selecciona y el clic izquierdo activa."""
    if event.type in MOUSE_EVENTS:
        for i, rect in enumerate(rects):
            if rect.collidepoint(event.pos):
                menu.select(i)
                if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                    activate(i)
                return
    elif event.type == pygame.KEYDOWN:
        if event.key in PREV_KEYS:
            menu.move_selection(-1)
        elif event.key in NEXT_KEYS:
            menu.move_selection(1)
        elif event.key in CONFIRM_KEYS:
            activate(menu.selected)


def is_click(event: pygame.event.Event) -> bool:
    return event.type == pygame.MOUSEBUTTONDOWN and event.button == 1


def is_key(event: pygame.event.Event, keys: Container[int]) -> bool:
    return event.type == pygame.KEYDOWN and event.key in keys


def is_dismiss(event: pygame.event.Event) -> bool:
    """Enter, Espacio o clic izquierdo: cierra un cartel (bienvenida, página del libro)."""
    return is_key(event, CONFIRM_KEYS) or is_click(event)


def button_rects(n: int) -> list[pygame.Rect]:
    return menu_button_rects(config.SCREEN_WIDTH, config.SCREEN_HEIGHT, n)
