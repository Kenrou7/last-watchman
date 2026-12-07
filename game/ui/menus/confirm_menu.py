"""Opciones de "¿Partida nueva?": cancelar primero, así Enter por error no borra nada."""

from game.core.state import GameState
from game.i18n import t
from game.ui.menu import ConfirmOption
from game.ui.menu_items import CONFIRM_MENU, MenuItem

CONFIRM_MENU.add(
    MenuItem(ConfirmOption.CANCEL, 0, lambda _: t("confirm.cancel"), GameState.show_menu)
)
CONFIRM_MENU.add(
    MenuItem(ConfirmOption.CONFIRM, 10, lambda _: t("confirm.confirm"), GameState.new_game)
)
