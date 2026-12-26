"""Parte de `GameState` (game/core/state.py) para los submenús del menú de inicio:
abrirlos, activar una opción y volver. Sin dibujado.

Un submenú es un `Menu` (game/ui/menu_items.py) cuyas opciones se registran como las del
menú de inicio; se abre desde una opción del padre (game/ui/submenus.py). Siempre termina
en "Volver".
"""

from enum import Enum
from typing import TYPE_CHECKING, cast

from game.core.state_base import StateBase
from game.ui.menu import Screen, Selection
from game.ui.menu_items import Menu
from game.ui.submenu_view import SubmenuOption, SubmenuScreen

if TYPE_CHECKING:
    from game.core.state import GameState


class SubmenuMixin(StateBase):
    def _submenu_selection(self) -> Selection[Enum]:
        # Las opciones leen el estado entero (GameState), no solo esta parte.
        options = self.submenu.options(cast("GameState", self))
        return Selection([*options, SubmenuOption.BACK])

    def open_submenu(self, menu: Menu, opener: Enum) -> None:
        """Abre `menu`; con una sola opción visible la activa directo (no hay nada que elegir)."""
        state = cast("GameState", self)
        options = menu.options(state)
        if len(options) == 1:
            menu.activate(state, options[0])
            return
        self.submenu = menu
        self.submenu_opener = opener
        self.submenu_menu = self._submenu_selection()
        self.screen = SubmenuScreen.SUBMENU

    def activate_submenu(self, index: int) -> None:
        """Activa la opción `index`. Si el submenú sigue abierto (idioma, volumen…), se
        rearma por si cambió qué se ve, con el cursor en el mismo lugar."""
        key = self.submenu_menu.items[index]
        if key is SubmenuOption.BACK:
            self.close_submenu()
            return
        self.submenu.activate(cast("GameState", self), key)
        if self.screen is SubmenuScreen.SUBMENU:
            menu = self._submenu_selection()
            menu.select(min(index, len(menu.items) - 1))
            self.submenu_menu = menu

    def close_submenu(self) -> None:
        """Vuelve al menú de inicio, con el cursor en la opción que abrió el submenú."""
        self.show_menu()
        if self.screen is Screen.MENU and self.submenu_opener in self.main_menu.items:
            self.main_menu.select(self.main_menu.items.index(self.submenu_opener))
