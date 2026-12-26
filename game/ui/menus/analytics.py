"""Opción "Enviar datos anónimos: Sí/No" de Opciones: prende o apaga las métricas."""

from enum import Enum, auto

from game.core.state import GameState
from game.i18n import t
from game.ui.menu_items import OPTIONS_MENU, MenuItem


class AnalyticsOption(Enum):
    TOGGLE = auto()


def _label(state: GameState) -> str:
    """Sin responder cuenta como "No": no se envía nada."""
    answer = t("consent.yes") if state.profile.analytics else t("consent.no")
    return t("menu.analytics", value=answer)


# Última de Opciones, después de "Guardado" (40)
OPTIONS_MENU.add(MenuItem(AnalyticsOption.TOGGLE, 50, _label, GameState.toggle_analytics))
