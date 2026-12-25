"""Opción "Novedades" del menú de inicio: qué cambió en cada salida.

El texto avisa cuando hay una salida que el jugador todavía no vio; el aviso nunca abre
la pantalla solo.
"""

from game.core.state import GameState
from game.i18n import t
from game.news.news_view import NewsOption
from game.ui.menu_items import MAIN_MENU, MenuItem


def _label(state: GameState) -> str:
    return t("menu.news_new" if state.has_unseen_news else "menu.news")


# Después de "Repetir tutorial" (45), antes de "Guardado" (48)
MAIN_MENU.add(MenuItem(NewsOption.OPEN, 47, _label, GameState.open_news))
