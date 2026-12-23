"""Opción "Enviar datos anónimos: Sí/No" del menú de inicio: prende o apaga las métricas."""

from enum import Enum, auto

from game.core.state import GameState
from game.i18n import t
from game.ui.menu_items import MAIN_MENU, MenuItem


class AnalyticsOption(Enum):
    TOGGLE = auto()


def _label(state: GameState) -> str:
    """Sin responder cuenta como "No": no se envía nada."""
    answer = t("consent.yes") if state.profile.analytics else t("consent.no")
    return t("menu.analytics", value=answer)


# Después de "Guardado" (48), antes del idioma (50)
MAIN_MENU.add(MenuItem(AnalyticsOption.TOGGLE, 49, _label, GameState.toggle_analytics))
