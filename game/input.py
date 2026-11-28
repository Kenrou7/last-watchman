"""Traduce teclas a acciones del juego."""

import pygame

LEFT_KEYS = (pygame.K_a, pygame.K_LEFT)
RIGHT_KEYS = (pygame.K_d, pygame.K_RIGHT)
UP_KEYS = (pygame.K_w, pygame.K_UP)
DOWN_KEYS = (pygame.K_s, pygame.K_DOWN)
RESTART_KEYS = (pygame.K_r, pygame.K_RETURN, pygame.K_KP_ENTER)


def direction_from_keys(pressed) -> tuple[int, int]:
    """`pressed` es indexable por código de tecla (ej. pygame.key.get_pressed())."""
    def any_down(keys):
        return any(pressed[k] for k in keys)

    dx = int(any_down(RIGHT_KEYS)) - int(any_down(LEFT_KEYS))
    dy = int(any_down(DOWN_KEYS)) - int(any_down(UP_KEYS))
    return dx, dy


def is_restart_key(key: int) -> bool:
    return key in RESTART_KEYS
