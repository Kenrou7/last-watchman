"""Una opción del menú de inicio que abre un submenú (Historia, Opciones)."""

from enum import Enum

from game.core.state import GameState
from game.i18n import t
from game.ui.menu_items import Menu, MenuItem


def submenu_item(key: Enum, order: int, submenu: Menu) -> MenuItem:
    """ "Historia ›" (con la marca de "nuevo" si alguna opción de adentro la lleva)."""
    if submenu.title_key is None:
        raise ValueError(f"el menú {key} necesita title_key para abrirse como submenú")
    title_key = submenu.title_key

    def label(state: GameState) -> str:
        text = t("menu.submenu", name=t(title_key))
        return text + t("menu.new_mark") if submenu.marked(state) else text

    def open_it(state: GameState) -> None:
        state.open_submenu(submenu, key)

    return MenuItem(key, order, label, open_it, marked=submenu.marked)
