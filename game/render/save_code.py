"""Dibujado de la pantalla "Guardado": botones, aviso y código. No modifica el estado."""

import pygame

from game.core.save_transfer_view import SaveAction, SaveStatus
from game.core.state import GameState
from game.i18n import t
from game.render import palette as pal
from game.render.menus import Fonts, draw_panel
from game.ui import ui_config
from game.ui.code_wrap import chars_per_line, wrap_code
from game.ui.layout import save_code_rects
from game.ui.touch import hint

LABELS = {
    SaveAction.EXPORT: "save_code.export",
    SaveAction.IMPORT: "save_code.import",
    SaveAction.BACK: "save_code.back",
}
LINE_HEIGHT = 26  # px entre líneas del código


def _center(screen: pygame.Surface, surf: pygame.Surface, y: int) -> None:
    screen.blit(surf, surf.get_rect(center=(screen.get_width() // 2, y)))


def code_lines(code: str, font: pygame.font.Font) -> list[str]:
    """El código cortado para que entre en `SAVE_CODE_WIDTH` px con esa fuente."""
    per_line = chars_per_line(font.size(code)[0], code, ui_config.SAVE_CODE_WIDTH)
    return wrap_code(code, per_line, ui_config.SAVE_CODE_MAX_LINES)


def draw_save_code(screen: pygame.Surface, state: GameState, fonts: Fonts) -> None:
    view = state.save_transfer
    w, h = screen.get_size()
    _center(screen, fonts.big.render(t("save_code.title"), True, pal.ACCENT), 70)
    for i, key in enumerate(("save_code.explain", "save_code.explain2")):
        _center(screen, fonts.small.render(t(key), True, pal.TEXT_DIM), 128 + i * 28)
    rects = save_code_rects(w, h, len(view.menu.items))
    for i, (action, rect) in enumerate(zip(view.menu.items, rects, strict=True)):
        draw_panel(screen, rect, i == view.menu.selected)
        label = fonts.mid.render(t(LABELS[action]), True, pal.TEXT)
        screen.blit(label, label.get_rect(center=rect.center))
    y = rects[0].bottom + 40
    if view.status is not None:
        color = pal.TEXT_LOCKED if view.status is SaveStatus.INVALID else pal.GOLD
        text = t("save_code.status." + view.status.value)
        _center(screen, fonts.small.render(text, True, color), y)
    if view.code is not None:
        y += 44
        _center(screen, fonts.small.render(t("save_code.code_label"), True, pal.TEXT_DIM), y)
        for line in code_lines(view.code, fonts.small):
            y += LINE_HEIGHT
            _center(screen, fonts.small.render(line, True, pal.TEXT), y)
    footer = fonts.small.render(hint(state.touch, "save_code.hint"), True, pal.TEXT_DIM)
    _center(screen, footer, h - 30)
