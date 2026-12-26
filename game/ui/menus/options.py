"""Opción "Opciones ›" del menú de inicio: abre el submenú con idioma, música, tutorial,
guardado y métricas (cada una se registra en su archivo, en OPTIONS_MENU)."""

from game.ui.menu import MenuOption
from game.ui.menu_items import MAIN_MENU, OPTIONS_MENU
from game.ui.submenus import submenu_item

# Última del menú de inicio, después de "Novedades" (40)
MAIN_MENU.add(submenu_item(MenuOption.OPTIONS, 50, OPTIONS_MENU))
