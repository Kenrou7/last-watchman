"""Opciones de los menús (inicio, submenús, pausa, "¿Partida nueva?") por registro. Sin dibujado.

Cada opción se registra desde un módulo de game/ui/menus/ con su texto, su acción,
su lugar y cuándo se muestra. Sumar una opción es agregar un archivo ahí.
"""

from collections.abc import Callable
from dataclasses import dataclass
from enum import Enum
from typing import TYPE_CHECKING

from game.core.registry import Registry

if TYPE_CHECKING:
    from game.core.state import GameState

MENUS_PACKAGE = "game.ui.menus"


def _always(_state: "GameState") -> bool:
    return True


def _never(_state: "GameState") -> bool:
    return False


@dataclass(frozen=True)
class MenuItem:
    key: Enum
    order: int  # de arriba hacia abajo
    label: Callable[["GameState"], str]
    action: Callable[["GameState"], None]
    visible: Callable[["GameState"], bool] = _always
    marked: Callable[["GameState"], bool] = _never  # lleva la marca de "nuevo"


class Menu:
    def __init__(self, name: str, title_key: str | None = None) -> None:
        """`title_key`: texto (game/i18n) del título, si el menú es un submenú."""
        self.title_key = title_key
        self._items: Registry[Enum, MenuItem] = Registry(f"opción del menú {name}", MENUS_PACKAGE)

    def add(self, item: MenuItem) -> None:
        self._items.register(item.key, item)

    def remove(self, key: Enum) -> None:
        self._items.unregister(key)

    def options(self, state: "GameState") -> list[Enum]:
        """Las opciones que se ven ahora, en orden."""
        items = sorted(self._items.values(), key=lambda i: i.order)
        return [i.key for i in items if i.visible(state)]

    def marked(self, state: "GameState") -> bool:
        """Alguna opción que se ve ahora lleva la marca de "nuevo"."""
        return any(i.marked(state) for i in self._items.values() if i.visible(state))

    def labels(self, state: "GameState") -> dict[Enum, str]:
        """Texto de cada opción registrada, se vea o no."""
        return {i.key: i.label(state) for i in self._items.values()}

    def activate(self, state: "GameState", key: Enum) -> None:
        self._items.get(key).action(state)


MAIN_MENU = Menu("de inicio")
PAUSE_MENU = Menu("de pausa")
CONFIRM_MENU = Menu("de partida nueva")
# Submenús del menú de inicio: sus opciones se registran igual; las abre `submenu_item`
STORY_MENU = Menu("Historia", "menu.story")
OPTIONS_MENU = Menu("Opciones", "menu.options")
