"""Dibujado del corte de nivel: onda desde el jugador, destello y cartel "Nivel N"."""

from dataclasses import dataclass

import pygame

from game import palette as pal
from game.level_break import LevelBreak

WAVE_PART = 0.4  # fracción del corte que tarda la onda en llegar a su radio máximo
FLASH_PART = 0.25  # fracción del corte que dura el destello
FLASH_ALPHA = 150  # opacidad inicial del destello
WAVE_WIDTH = 6  # px del anillo


@dataclass(frozen=True)
class BreakView:
    """Lo que se ve en un instante del corte (testeable sin pantalla)."""

    title: str
    wave_radius: float  # px; 0 = la onda ya pasó
    flash_alpha: int  # 0..255


def break_view(brk: LevelBreak, max_radius: float) -> BreakView:
    t = brk.progress
    wave = max_radius * t / WAVE_PART if t < WAVE_PART else 0.0
    flash = round(FLASH_ALPHA * (1 - t / FLASH_PART)) if t < FLASH_PART else 0
    return BreakView(f"Nivel {brk.level}", wave, flash)


def draw_level_break(
    screen: pygame.Surface, brk: LevelBreak, center: tuple[float, float], font: pygame.font.Font
) -> None:
    w, h = screen.get_size()
    view = break_view(brk, max_radius=float(max(w, h)))
    if view.flash_alpha > 0:
        flash = pygame.Surface((w, h), pygame.SRCALPHA)
        flash.fill((*pal.HIT_FLASH, view.flash_alpha))
        screen.blit(flash, (0, 0))
    if view.wave_radius > WAVE_WIDTH:
        pygame.draw.circle(screen, pal.ACCENT, center, view.wave_radius, WAVE_WIDTH)
    title = font.render(view.title, True, pal.ACCENT)
    screen.blit(title, title.get_rect(center=(w // 2, h // 2)))
