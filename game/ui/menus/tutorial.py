"""Opción "Repetir tutorial" del menú de inicio: lo vuelve a mostrar desde el principio."""

from game.core.state import GameState
from game.i18n import t
from game.ui.menu import MenuOption
from game.ui.menu_items import MAIN_MENU, MenuItem

# Después de Historia (30) y el libro (40), antes del idioma (50)
MAIN_MENU.add(
    MenuItem(MenuOption.TUTORIAL, 45, lambda _: t("menu.tutorial"), GameState.replay_tutorial)
)
