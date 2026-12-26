"""Opción "Repetir tutorial" de Opciones: lo vuelve a mostrar desde el principio."""

from game.core.state import GameState
from game.i18n import t
from game.ui.menu import MenuOption
from game.ui.menu_items import OPTIONS_MENU, MenuItem

# Después de la música (20), antes de "Guardado" (40)
OPTIONS_MENU.add(
    MenuItem(MenuOption.TUTORIAL, 30, lambda _: t("menu.tutorial"), GameState.replay_tutorial)
)
