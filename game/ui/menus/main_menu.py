"""Opciones del menú de inicio: continuar, jugar, tienda, historia e idioma.

El libro de guardia (book.py) y "Repetir tutorial" (tutorial.py) se registran aparte.
"""

from game.core.state import GameState
from game.i18n import t
from game.ui.menu import MenuOption
from game.ui.menu_items import MAIN_MENU, MenuItem


def _continue_label(state: GameState) -> str:
    """ "Continuar (nivel de juego 11 · jugador 34)"."""
    progress = state.profile.progress
    player_level = 1 if progress is None else progress.player_level
    return t("menu.continue", game_level=state.continue_level, player_level=player_level)


def _play_label(state: GameState) -> str:
    """ "Jugar", o "Partida nueva" con progreso guardado (pide confirmación)."""
    label = t("menu.new_game") if state.has_progress else t("menu.play")
    if state.debug.active:  # nivel de inicio elegido con las flechas
        label += t("menu.start_level", level=state.debug.start_level)
    return label


def _has_progress(state: GameState) -> bool:
    return state.has_progress


for item in (
    MenuItem(MenuOption.CONTINUE, 0, _continue_label, GameState.continue_run, _has_progress),
    MenuItem(MenuOption.PLAY, 10, _play_label, GameState.play),
    MenuItem(MenuOption.SHOP, 20, lambda _: t("menu.shop"), GameState.open_shop),
    MenuItem(MenuOption.STORY, 30, lambda _: t("menu.story"), GameState.show_intro),
    MenuItem(
        MenuOption.LANGUAGE,
        50,
        lambda _: t("menu.language", name=t("language.name")),
        GameState.cycle_language,
    ),
):
    MAIN_MENU.add(item)
