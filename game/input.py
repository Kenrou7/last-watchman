"""Traduce teclas a acciones del juego."""

from typing import Protocol

import pygame

from game.debug import Cheat
from game.validation import require

LEFT_KEYS = (pygame.K_a, pygame.K_LEFT)
RIGHT_KEYS = (pygame.K_d, pygame.K_RIGHT)
UP_KEYS = (pygame.K_w, pygame.K_UP)
DOWN_KEYS = (pygame.K_s, pygame.K_DOWN)
RESTART_KEYS = (pygame.K_r, pygame.K_RETURN, pygame.K_KP_ENTER)


class KeyState(Protocol):
    def __getitem__(self, key: int) -> bool: ...


def direction_from_keys(pressed: KeyState, arrows_only: bool = False) -> tuple[int, int]:
    """`pressed` es indexable por código de tecla (ej. pygame.key.get_pressed()).

    Con `arrows_only` (modo debug) WASD no mueve: esas letras son trucos.
    """
    keys = _ARROWS if arrows_only else _ALL_DIRECTIONS

    def any_down(direction: tuple[int, ...]) -> bool:
        return any(pressed[k] for k in direction)

    left, right, up, down = keys
    dx = int(any_down(right)) - int(any_down(left))
    dy = int(any_down(down)) - int(any_down(up))
    return dx, dy


_ALL_DIRECTIONS = (LEFT_KEYS, RIGHT_KEYS, UP_KEYS, DOWN_KEYS)
_ARROWS = tuple(keys[1:] for keys in _ALL_DIRECTIONS)  # sin la letra de WASD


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
MENU_KEYS = (pygame.K_ESCAPE,)

# Silenciar la música: en cualquier pantalla
MUTE_KEYS = (pygame.K_m,)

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

# Modo debug (game/debug.py): F1 lo prende, F2 muestra las teclas, letras = trucos
DEBUG_TOGGLE_KEYS = (pygame.K_F1,)
DEBUG_HELP_KEYS = (pygame.K_F2,)
CHEAT_KEYS = {
    pygame.K_i: Cheat.GOD,
    pygame.K_h: Cheat.HEAL,
    pygame.K_k: Cheat.KILL_ALL,
    pygame.K_n: Cheat.NEXT_LEVEL,
    pygame.K_b: Cheat.NEXT_BOSS,
    pygame.K_x: Cheat.LEVEL_UP,
    pygame.K_g: Cheat.COINS,
    pygame.K_t: Cheat.SPEED,
}
# Menú principal con debug: flechas cambian el nivel de inicio (Shift = de a 10)
START_LEVEL_KEYS = {pygame.K_LEFT: -1, pygame.K_RIGHT: 1}

require(
    set(CHEAT_KEYS.values()) == set(Cheat),
    "modo debug",
    "cada truco necesita su tecla en CHEAT_KEYS",
)
