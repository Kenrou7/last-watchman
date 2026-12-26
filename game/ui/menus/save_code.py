"""Opción "Guardado" de Opciones: exportar e importar el guardado como código."""

from game.core.state import GameState
from game.i18n import t
from game.ui.menu import MenuOption
from game.ui.menu_items import OPTIONS_MENU, MenuItem

# Después de "Repetir tutorial" (30), antes de las métricas (50)
OPTIONS_MENU.add(
    MenuItem(MenuOption.SAVE_CODE, 40, lambda _: t("menu.save_code"), GameState.open_save_code)
)
