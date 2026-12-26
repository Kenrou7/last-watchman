"""Opciones del menú de pausa: seguir, mejoras pendientes, tienda, música y menú."""

from game.core.state import GameState
from game.i18n import t
from game.ui.menu import PauseOption
from game.ui.menu_items import PAUSE_MENU, MenuItem
from game.ui.volume_label import volume_label

for item in (
    MenuItem(PauseOption.RESUME, 0, lambda _: t("pause.resume"), GameState.toggle_pause),
    MenuItem(
        PauseOption.UPGRADES,
        10,
        lambda s: t("pause.upgrades", count=s.pending_count),
        GameState.open_pending,
    ),
    MenuItem(PauseOption.SHOP, 20, lambda _: t("pause.shop"), GameState.open_run_shop),
    MenuItem(
        PauseOption.VOLUME, 30, lambda s: volume_label(s.profile.audio), GameState.cycle_volume
    ),
    MenuItem(PauseOption.MENU, 40, lambda _: t("pause.menu"), GameState.abandon_run),
):
    PAUSE_MENU.add(item)
