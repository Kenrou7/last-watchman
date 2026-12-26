"""Opción "Libro de guardia" de Historia: solo si ya se leyó alguna página."""

from game.core.state import GameState
from game.i18n import t
from game.ui.menu import MenuOption
from game.ui.menu_items import STORY_MENU, MenuItem


def _has_pages(state: GameState) -> bool:
    return bool(state.profile.book)


# Después del prólogo (10)
STORY_MENU.add(
    MenuItem(MenuOption.BOOK, 20, lambda _: t("menu.book"), GameState.open_book, _has_pages)
)
