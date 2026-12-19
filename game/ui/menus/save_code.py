"""Opción "Guardado" del menú de inicio: exportar e importar el guardado como código."""

from game.core.state import GameState
from game.i18n import t
from game.ui.menu import MenuOption
from game.ui.menu_items import MAIN_MENU, MenuItem

# Después de "Repetir tutorial" (45), antes del idioma (50)
MAIN_MENU.add(
    MenuItem(MenuOption.SAVE_CODE, 48, lambda _: t("menu.save_code"), GameState.open_save_code)
)
