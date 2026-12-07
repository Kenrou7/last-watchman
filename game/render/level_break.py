"""Dibujado del corte de nivel: destello y cartel "Nivel N"."""

from dataclasses import dataclass

import pygame

from game.i18n import t
from game.render import palette as pal
from game.world.level_break import LevelBreak

FLASH_PART = 0.25  # fracción del corte que dura el destello
FLASH_ALPHA = 150  # opacidad inicial del destello


@dataclass(frozen=True)
class BreakView:
    """Lo que se ve en un instante del corte (testeable sin pantalla)."""

    title: str
    flash_alpha: int  # 0..255


def break_view(brk: LevelBreak) -> BreakView:
    elapsed = brk.progress
    flash = round(FLASH_ALPHA * (1 - elapsed / FLASH_PART)) if elapsed < FLASH_PART else 0
    return BreakView(t("level_break.title", level=brk.level), flash)


def draw_level_break(screen: pygame.Surface, brk: LevelBreak, font: pygame.font.Font) -> None:
    w, h = screen.get_size()
    view = break_view(brk)
    if view.flash_alpha > 0:
        flash = pygame.Surface((w, h), pygame.SRCALPHA)
        flash.fill((*pal.HIT_FLASH, view.flash_alpha))
        screen.blit(flash, (0, 0))
    title = font.render(view.title, True, pal.ACCENT)
    screen.blit(title, title.get_rect(center=(w // 2, h // 2)))
