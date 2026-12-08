"""Dibujado de subir de nivel: anillo cian que se abre desde el jugador y "¡Nivel N!".

Los anillos se arman una vez, uno por paso de radio; el texto, una vez por nivel
alcanzado. Por frame solo se elige el anillo, se le cambia la opacidad y se blitea.
"""

import pygame

from game.i18n import t
from game.progression import progression_config
from game.progression.level_fx import LevelUpFeedback
from game.render import palette as pal
from game.render.art.items import level_ring

RING_FRAMES = 16  # pasos de radio pre-renderizados: más, apertura más suave
TEXT_SHADOW = 2  # px del contorno oscuro del texto: se lee sobre el suelo y la niebla


def ring_index(progress: float, frames: int = RING_FRAMES) -> int:
    """Qué anillo pre-renderizado corresponde a ese avance (0 a 1)."""
    return min(frames - 1, int(progress * frames))


def ring_radii(frames: int = RING_FRAMES) -> list[float]:
    start, end = progression_config.LEVEL_UP_RING_RADIUS
    return [start + (end - start) * i / (frames - 1) for i in range(frames)]


def outlined_text(font: pygame.font.Font, text: str) -> pygame.Surface:
    """Texto claro con contorno oscuro, armado en una sola superficie."""
    fg = font.render(text, True, pal.LEVEL_UP_TEXT)
    shadow = font.render(text, True, pal.OUTLINE)
    d = TEXT_SHADOW
    surf = pygame.Surface((fg.get_width() + 2 * d, fg.get_height() + 2 * d), pygame.SRCALPHA)
    for dx in (0, d, 2 * d):
        for dy in (0, d, 2 * d):
            surf.blit(shadow, (dx, dy))
    surf.blit(fg, (d, d))
    return surf


class LevelUpRenderer:
    def __init__(self, font: pygame.font.Font) -> None:
        self.font = font
        self.rings = [level_ring(r) for r in ring_radii()]
        if pygame.display.get_surface() is not None:
            self.rings = [r.convert_alpha() for r in self.rings]
        self._text = ""
        self._text_surf: pygame.Surface | None = None

    def draw(self, screen: pygame.Surface, fx: LevelUpFeedback, center: tuple[int, int]) -> None:
        """`center`: el jugador en pantalla."""
        if not fx.active:
            return
        progress = fx.ring_progress
        if progress is not None:
            ring = self.rings[ring_index(progress)]
            ring.set_alpha(fx.ring_alpha)
            screen.blit(ring, ring.get_rect(center=center))
        alpha = fx.text_alpha
        if alpha > 0:
            text = self._banner(t("level_up.banner", level=fx.level))
            text.set_alpha(alpha)
            bottom = center[1] - progression_config.LEVEL_UP_TEXT_GAP - round(fx.text_rise)
            screen.blit(text, text.get_rect(midbottom=(center[0], bottom)))

    def _banner(self, text: str) -> pygame.Surface:
        """El texto ya armado; se vuelve a armar solo cuando cambia (otro nivel)."""
        if self._text_surf is None or text != self._text:
            self._text = text
            self._text_surf = outlined_text(self.font, text)
        return self._text_surf
