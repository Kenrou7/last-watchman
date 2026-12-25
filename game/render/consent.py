"""Dibujado de la pantalla del permiso de métricas: pregunta, botones y aclaración."""

import pygame

from game.core import config
from game.core.state import GameState
from game.i18n import t
from game.render import palette as pal
from game.render.menus import Fonts, draw_panel
from game.render.text import wrap_text
from game.telemetry.consent_view import ConsentOption
from game.ui import ui_config
from game.ui.layout import consent_rects
from game.ui.touch import hint

LABELS = {ConsentOption.YES: "consent.yes", ConsentOption.NO: "consent.no"}
QUESTION_TOP = 170  # px del borde de arriba a la primera línea de la pregunta
QUESTION_LINE = 44  # px entre líneas de la pregunta


def _center(screen: pygame.Surface, surf: pygame.Surface, y: int) -> None:
    screen.blit(surf, surf.get_rect(center=(screen.get_width() // 2, y)))


def question_lines(font: pygame.font.Font) -> list[str]:
    """La pregunta cortada para que entre en `CONSENT_TEXT_WIDTH` px con esa fuente."""
    return wrap_text(font, t("consent.question"), ui_config.CONSENT_TEXT_WIDTH)


def draw_consent(screen: pygame.Surface, state: GameState, fonts: Fonts) -> None:
    menu = state.consent_menu
    _center(screen, fonts.big.render(t("consent.title"), True, pal.ACCENT), 80)
    for i, line in enumerate(question_lines(fonts.mid)):
        _center(screen, fonts.mid.render(line, True, pal.TEXT), QUESTION_TOP + i * QUESTION_LINE)
    rects = consent_rects(config.SCREEN_WIDTH, config.SCREEN_HEIGHT, len(menu.items))
    for i, (option, rect) in enumerate(zip(menu.items, rects, strict=True)):
        draw_panel(screen, rect, i == menu.selected)
        label = fonts.mid.render(t(LABELS[option]), True, pal.TEXT)
        screen.blit(label, label.get_rect(center=rect.center))
    _center(screen, fonts.small.render(t("consent.note"), True, pal.TEXT_DIM), rects[0].bottom + 40)
    footer = fonts.small.render(hint(state.touch, "consent.hint"), True, pal.TEXT_DIM)
    _center(screen, footer, screen.get_height() - 30)
