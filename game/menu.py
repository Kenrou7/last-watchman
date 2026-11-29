"""Pantallas del juego y menús de opciones (inicio, pausa, tienda). Sin dibujado."""

from collections.abc import Sequence
from enum import Enum, auto
from typing import Generic, TypeVar

T = TypeVar("T")


class Screen(Enum):
    """Pantalla activa. La pausa y la elección de mejoras son overlays de PLAYING."""

    MENU = auto()
    PLAYING = auto()
    GAME_OVER = auto()
    SHOP = auto()


class MenuOption(Enum):
    PLAY = auto()
    SHOP = auto()


class PauseOption(Enum):
    RESUME = auto()
    MENU = auto()


class Selection(Generic[T]):  # noqa: UP046 - target py311: sin sintaxis de genéricos PEP 695
    """Lista de opciones con una elegida; las flechas dan la vuelta."""

    def __init__(self, items: Sequence[T]) -> None:
        if not items:
            raise ValueError("Un menú necesita al menos una opción")
        self.items = list(items)
        self.selected = 0

    @property
    def current(self) -> T:
        return self.items[self.selected]

    def reset(self) -> None:
        self.selected = 0

    def select(self, index: int) -> None:
        self.selected = index

    def move_selection(self, delta: int) -> None:
        self.selected = (self.selected + delta) % len(self.items)
