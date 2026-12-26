"""Opción "Música" de Opciones: pasa al siguiente volumen (igual que en la pausa)."""

from enum import Enum, auto

from game.core.state import GameState
from game.ui.menu_items import OPTIONS_MENU, MenuItem
from game.ui.volume_label import volume_label


class OptionsOption(Enum):
    VOLUME = auto()


# Después del idioma (10), antes de "Repetir tutorial" (30)
OPTIONS_MENU.add(
    MenuItem(
        OptionsOption.VOLUME, 20, lambda s: volume_label(s.profile.audio), GameState.cycle_volume
    )
)
