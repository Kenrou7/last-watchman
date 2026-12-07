"""Dibujado de los controles táctiles y del aviso de girar el celular. No modifica el estado.

Las partes con transparencia se arman una vez; por frame solo se blitean.
"""

import pygame

from game.core.state import GameState
from game.i18n import t
from game.render import palette as pal
from game.render.menus import Fonts
from game.render.skills import SKILL_ICONS, slot_views
from game.ui import ui_config
from game.ui.menu import Screen
from game.ui.touch import pause_button_rect, skill_button_centers

BASE_ALPHA = 90  # base del joystick y fondo de los botones: se ve el juego detrás
KNOB_ALPHA = 150
COOLDOWN_ALPHA = 170
ROTATE_HINT_FONT = 64


def _disc(radius: int, color: pal.Color, alpha: int) -> pygame.Surface:
    surf = pygame.Surface((radius * 2, radius * 2), pygame.SRCALPHA)
    pygame.draw.circle(surf, (*color, alpha), (radius, radius), radius)
    return surf


class TouchRenderer:
    def __init__(self) -> None:
        self.stick_base = _disc(ui_config.TOUCH_STICK_RADIUS, pal.PANEL, BASE_ALPHA)
        self.knob = _disc(ui_config.TOUCH_KNOB_RADIUS, pal.TEXT, KNOB_ALPHA)
        self.button = _disc(ui_config.TOUCH_SKILL_RADIUS, pal.PANEL, KNOB_ALPHA)
        self.cooldown = _disc(ui_config.TOUCH_SKILL_RADIUS, pal.SKILL_COOLDOWN[:3], COOLDOWN_ALPHA)
        self.rotate_font = pygame.font.Font(None, ROTATE_HINT_FONT)

    def draw(self, screen: pygame.Surface, state: GameState, fonts: Fonts) -> None:
        if state.touch.portrait:
            self._draw_rotate(screen, fonts)
            return
        touch = state.touch
        if not touch.active or state.screen is not Screen.PLAYING:
            return
        if state.choosing or not (state.paused or state.welcoming):
            self._draw_pause_button(screen)
        if not state.in_play:
            return
        self._draw_skill_buttons(screen, state, fonts.mid)
        if touch.stick is not None:
            s = touch.stick
            screen.blit(self.stick_base, self.stick_base.get_rect(center=s.base))
            screen.blit(self.knob, self.knob.get_rect(center=s.knob))

    def _draw_pause_button(self, screen: pygame.Surface) -> None:
        rect = pause_button_rect(screen.get_width())
        pygame.draw.rect(screen, pal.PANEL, rect, border_radius=12)
        pygame.draw.rect(screen, pal.PANEL_EDGE, rect, 2, border_radius=12)
        bar_w, bar_h = rect.width // 7, rect.height // 2
        for dx in (-bar_w, bar_w):
            bar = pygame.Rect(0, 0, bar_w, bar_h)
            bar.center = (rect.centerx + dx, rect.centery)
            pygame.draw.rect(screen, pal.TEXT, bar)

    def _draw_skill_buttons(
        self, screen: pygame.Surface, state: GameState, mid: pygame.font.Font
    ) -> None:
        views = slot_views(state.skills)
        w, h = screen.get_size()
        r = ui_config.TOUCH_SKILL_RADIUS
        for view, center in zip(views, skill_button_centers(len(views), w, h), strict=True):
            if view.skill is None:
                pygame.draw.circle(screen, pal.PANEL_EDGE, center, r, 2)
                continue
            screen.blit(self.button, self.button.get_rect(center=center))
            pygame.draw.circle(screen, SKILL_ICONS[view.skill], center, r * 2 // 3)
            initial = mid.render(view.name[:1], True, pal.OUTLINE)
            screen.blit(initial, initial.get_rect(center=center))
            ready = view.charge >= 1
            if not ready:
                screen.blit(self.cooldown, self.cooldown.get_rect(center=center))
                secs = mid.render(view.seconds, True, pal.TEXT)
                screen.blit(secs, secs.get_rect(center=center))
            pygame.draw.circle(screen, pal.ACCENT if ready else pal.PANEL_EDGE, center, r, 3)

    def _draw_rotate(self, screen: pygame.Surface, fonts: Fonts) -> None:
        """En vertical la pantalla queda chiquita: letra grande, que se lea igual."""
        screen.fill(pal.NIGHT)
        cx, cy = screen.get_rect().center
        title = fonts.big.render(t("touch.rotate"), True, pal.ACCENT)
        screen.blit(title, title.get_rect(center=(cx, cy - 50)))
        hint = self.rotate_font.render(t("touch.rotate_hint"), True, pal.TEXT)
        screen.blit(hint, hint.get_rect(center=(cx, cy + 40)))
