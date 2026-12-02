"""Traduce teclas a acciones del juego."""

from collections.abc import Iterable
from typing import Protocol

import pygame

LEFT_KEYS = (pygame.K_a, pygame.K_LEFT)
RIGHT_KEYS = (pygame.K_d, pygame.K_RIGHT)
UP_KEYS = (pygame.K_w, pygame.K_UP)
DOWN_KEYS = (pygame.K_s, pygame.K_DOWN)
RESTART_KEYS = (pygame.K_r, pygame.K_RETURN, pygame.K_KP_ENTER)


class KeyState(Protocol):
    def __getitem__(self, key: int) -> bool: ...


def direction_from_keys(pressed: KeyState) -> tuple[int, int]:
    """`pressed` es indexable por código de tecla (ej. pygame.key.get_pressed())."""

    def any_down(keys: Iterable[int]) -> bool:
        return any(pressed[k] for k in keys)

    dx = int(any_down(RIGHT_KEYS)) - int(any_down(LEFT_KEYS))
    dy = int(any_down(DOWN_KEYS)) - int(any_down(UP_KEYS))
    return dx, dy


def is_restart_key(key: int) -> bool:
    return key in RESTART_KEYS


# Elección de mejoras
CHOICE_KEYS = {
    pygame.K_1: 0,
    pygame.K_2: 1,
    pygame.K_3: 2,
    pygame.K_KP1: 0,
    pygame.K_KP2: 1,
    pygame.K_KP3: 2,
}
PREV_KEYS = (pygame.K_LEFT, pygame.K_UP, pygame.K_a, pygame.K_w)
NEXT_KEYS = (pygame.K_RIGHT, pygame.K_DOWN, pygame.K_d, pygame.K_s)
CONFIRM_KEYS = (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE)

# Habilidades (durante la partida): espacio 0 y 1
SKILL_KEYS = {pygame.K_q: 0, pygame.K_e: 1}

# Pausa (durante la partida) y vuelta al menú (desde el Game over)
PAUSE_KEYS = (pygame.K_ESCAPE, pygame.K_p)
MENU_KEYS = (pygame.K_m, pygame.K_ESCAPE)

# Tienda (desde el menú o el Game over)
SHOP_KEYS = (pygame.K_t,)
SHOP_BACK_KEYS = (pygame.K_t, pygame.K_ESCAPE, pygame.K_BACKSPACE)
SHOP_BUY_KEYS = {
    pygame.K_1: 0,
    pygame.K_2: 1,
    pygame.K_3: 2,
    pygame.K_4: 3,
    pygame.K_KP1: 0,
    pygame.K_KP2: 1,
    pygame.K_KP3: 2,
    pygame.K_KP4: 3,
}
