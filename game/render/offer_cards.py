"""Contenido de las tarjetas de elección, armado una vez por oferta.

El texto se corta y se renderiza al abrir la oferta (o al cambiar de idioma),
no en cada frame: por frame solo se blitean las superficies guardadas.
"""

from dataclasses import dataclass

import pygame

from game.i18n import language
from game.progression.upgrades import CardText
from game.render import palette as pal
from game.render.text import wrap_text
from game.ui import ui_config


@dataclass(frozen=True)
class CardLines:
    """Las líneas de una tarjeta ya cortadas (testeable sin píxeles)."""

    title: str
    description: list[str]
    level: str


def card_width() -> int:
    """Ancho útil del texto de una tarjeta."""
    return ui_config.UPGRADE_CARD_W - 2 * ui_config.UPGRADE_CARD_PADDING


def card_layout(font: pygame.font.Font, card: CardText, width: int | None = None) -> CardLines:
    """Corta la descripción por palabras; título y nivel van en una línea cada uno.

    Lo que no entra no se achica: los tests exigen que ningún texto pase de
    `UPGRADE_CARD_DESC_LINES` líneas.
    """
    return CardLines(
        card.title, wrap_text(font, card.description, width or card_width()), card.level
    )


class OfferCardRenderer:
    def __init__(self, font: pygame.font.Font, mid_font: pygame.font.Font) -> None:
        self.font = font
        self.mid_font = mid_font
        self._key: tuple[str, tuple[CardText, ...]] | None = None
        self._surfaces: list[pygame.Surface] = []

    def surfaces(self, cards: list[CardText]) -> list[pygame.Surface]:
        """Una superficie transparente del tamaño de la tarjeta por opción; se rearma
        solo si cambió el idioma o la oferta."""
        key = (language(), tuple(cards))
        if key != self._key:
            self._surfaces = [self._build(i, card) for i, card in enumerate(cards)]
            self._key = key
        return self._surfaces

    def _build(self, index: int, card: CardText) -> pygame.Surface:
        lines = card_layout(self.font, card)
        surf = pygame.Surface((ui_config.UPGRADE_CARD_W, ui_config.UPGRADE_CARD_H), pygame.SRCALPHA)
        cx = surf.get_width() // 2
        gap = ui_config.UPGRADE_CARD_LINE_GAP
        y = ui_config.UPGRADE_CARD_TOP
        for font, text in ((self.font, f"[{index + 1}]"), (self.mid_font, lines.title)):
            line = font.render(text, True, pal.TEXT)
            surf.blit(line, line.get_rect(midtop=(cx, y)))
            y += line.get_height() + gap
        # Zona de descripción de alto fijo: el nivel no se mueve ni la pisa
        for text in lines.description:
            line = self.font.render(text, True, pal.TEXT)
            surf.blit(line, line.get_rect(midtop=(cx, y)))
            y += line.get_height() + ui_config.UPGRADE_CARD_DESC_GAP
        level = self.font.render(lines.level, True, pal.TEXT)
        surf.blit(
            level, level.get_rect(midbottom=(cx, surf.get_height() - ui_config.UPGRADE_CARD_TOP))
        )
        return surf
