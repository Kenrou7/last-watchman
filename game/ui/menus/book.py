"""Opción "Libro de guardia" del menú de inicio: solo si ya se leyó alguna página."""

from game.core.state import GameState
from game.i18n import t
from game.ui.menu import MenuOption
from game.ui.menu_items import MAIN_MENU, MenuItem


def _has_pages(state: GameState) -> bool:
    return bool(state.profile.book)


MAIN_MENU.add(
    MenuItem(MenuOption.BOOK, 40, lambda _: t("menu.book"), GameState.open_book, _has_pages)
)
