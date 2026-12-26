"""Dibujado de un submenú del menú de inicio (Historia, Opciones). No modifica el estado."""

from dataclasses import dataclass

import pygame

from game.core.state import GameState
from game.i18n import t
from game.render import palette as pal
from game.render.menus import Fonts, blit_center, draw_buttons
from game.ui import ui_config
from game.ui.layout import main_menu_rects
from game.ui.submenu_view import SubmenuOption
from game.ui.touch import hint


@dataclass(frozen=True)
class SubmenuRects:
    """Dónde quedó cada parte del submenú (para verificar que todo entra)."""

    title: pygame.Rect
    buttons: pygame.Rect
    hint: pygame.Rect

    def all(self) -> list[pygame.Rect]:
        return [self.title, self.buttons, self.hint]


def submenu_labels(state: GameState) -> dict:
    """Texto de cada opción del submenú abierto, y de "Volver"."""
    return {**state.submenu.labels(state), SubmenuOption.BACK: t("submenu.back")}


def draw_submenu(screen: pygame.Surface, state: GameState, fonts: Fonts) -> SubmenuRects:
    """Título, botones (como los del menú de inicio) y la ayuda debajo."""
    if state.submenu.title_key is None:
        raise ValueError("el submenú abierto no tiene title_key")
    cx = screen.get_width() // 2
    buttons = draw_buttons(
        screen, state.submenu_menu, submenu_labels(state), fonts, main_menu_rects
    )
    title = fonts.big.render(t(state.submenu.title_key), True, pal.ACCENT)
    title_rect = blit_center(screen, title, (cx, buttons.top - ui_config.SUBMENU_TITLE_GAP))
    help_text = fonts.small.render(hint(state.touch, "submenu.hint"), True, pal.TEXT)
    hint_rect = blit_center(screen, help_text, (cx, buttons.bottom + ui_config.MAIN_MENU_HINT_GAP))
    return SubmenuRects(title_rect, buttons, hint_rect)
