"""Opción "Idioma" de Opciones: pasa al idioma siguiente y lo guarda."""

from game.core.state import GameState
from game.i18n import t
from game.ui.menu import MenuOption
from game.ui.menu_items import OPTIONS_MENU, MenuItem

# Primera de Opciones: antes del volumen (20)
OPTIONS_MENU.add(
    MenuItem(
        MenuOption.LANGUAGE,
        10,
        lambda _: t("menu.language", name=t("language.name")),
        GameState.cycle_language,
    )
)
