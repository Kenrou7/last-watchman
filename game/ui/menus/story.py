"""Opciones de Historia: "Historia ›" en el menú de inicio y "Prólogo" adentro.

El libro de guardia (book.py) se suma al submenú aparte. Sin libro, "Historia" abre
el prólogo directo.
"""

from enum import Enum, auto

from game.core.state import GameState
from game.i18n import t
from game.ui.menu import MenuOption
from game.ui.menu_items import MAIN_MENU, STORY_MENU, MenuItem
from game.ui.submenus import submenu_item


class StoryOption(Enum):
    PROLOGUE = auto()  # vuelve a mostrar la intro


# Después de "Tienda" (20), antes de "Novedades" (40)
MAIN_MENU.add(submenu_item(MenuOption.STORY, 30, STORY_MENU))
# Antes del libro de guardia (20)
STORY_MENU.add(
    MenuItem(StoryOption.PROLOGUE, 10, lambda _: t("story.prologue"), GameState.show_intro)
)
