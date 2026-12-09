"""Dibujado de la historia de los jefes: animación de victoria, página del libro de
guardia (en la partida y en el libro del menú), fila de grandes faroles y final.

Los textos de las páginas se arman una vez por idioma y se guardan; la animación
son unos círculos por frame, nada pesado. No modifica el estado.
"""

import pygame

from game.core.state import GameState
from game.i18n import language, t
from game.render import palette as pal
from game.render.art.items import great_lantern
from game.render.intro import text_block
from game.story.chronicle import Chronicle, page_text_key
from game.story.story_defs import STORY

PAGE_WIDTH = 860  # panel de la página: el alto se ajusta al texto
PAGE_MIN_HEIGHT = 220
PAGE_PADDING = 36  # px entre el borde del panel y el texto
LANTERN_ICON = 14  # px de ancho de cada gran farol de la fila
LANTERN_GAP = 8
RINGS = 3  # anillos de luz de la animación de victoria
RING_GAP = 40  # px entre anillos
VICTORY_REACH = 420  # px hasta donde llega la luz de la victoria
LANTERN_REACH = 900  # y la del gran farol: toda la pantalla


class StoryRenderer:
    def __init__(self, font: pygame.font.Font, mid_font: pygame.font.Font) -> None:
        self.font = font
        self.mid_font = mid_font
        self._pages: dict[tuple[str, str], pygame.Surface] = {}
        self._icons = {lit: great_lantern(LANTERN_ICON, lit) for lit in (False, True)}

    def _page_text(self, key: str) -> pygame.Surface:
        cache_key = (language(), key)
        if cache_key not in self._pages:
            width = PAGE_WIDTH - 2 * PAGE_PADDING
            self._pages[cache_key] = text_block(self.font, t(key), width)
        return self._pages[cache_key]

    def draw_victory(
        self, screen: pygame.Surface, chronicle: Chronicle, center: tuple[int, int]
    ) -> None:
        """La niebla se abre: anillos de luz que salen del farol y se apagan.

        Con un gran farol llegan a toda la pantalla y se anuncia cuántos van.
        """
        progress = chronicle.progress
        reach = LANTERN_REACH if chronicle.lantern else VICTORY_REACH
        fade = 1.0 - progress
        color = tuple(round(c * fade) for c in pal.LAMP_GLOW)
        for i in range(RINGS):
            radius = round(progress * reach) - i * RING_GAP
            if radius > 0:
                pygame.draw.circle(screen, color, center, radius, max(1, round(6 * fade)))
        if chronicle.lantern:
            text = t("story.lantern", lit=chronicle.lantern, total=STORY.lantern_count)
            label = self.mid_font.render(text, True, pal.ACCENT)
            label.set_alpha(round(255 * min(1.0, 3 * fade)))
            screen.blit(label, label.get_rect(center=(screen.get_width() // 2, 150)))

    def draw_page(
        self,
        screen: pygame.Surface,
        title: str,
        key: str,
        footer: str,
        heading: str | None = None,
    ) -> pygame.Rect:
        """Una página: título arriba, texto en el panel y una ayuda abajo."""
        w, h = screen.get_size()
        text = self._page_text(key)
        heart = None if heading is None else self.font.render(heading, True, pal.GOLD_LIGHT)
        extra = 0 if heart is None else heart.get_height() + PAGE_PADDING // 2
        panel = pygame.Rect(0, 0, PAGE_WIDTH, text.get_height() + extra + 2 * PAGE_PADDING)
        panel.height = max(panel.height, PAGE_MIN_HEIGHT)
        panel.center = (w // 2, h // 2 + 20)
        pygame.draw.rect(screen, pal.PAGE, panel, border_radius=10)
        pygame.draw.rect(screen, pal.PANEL_EDGE, panel, 1, border_radius=10)
        head = self.mid_font.render(title, True, pal.ACCENT)
        screen.blit(head, head.get_rect(midbottom=(w // 2, panel.top - 16)))
        top = panel.top + PAGE_PADDING
        if heart is not None:
            screen.blit(heart, heart.get_rect(midtop=(w // 2, top)))
            top += extra
        screen.blit(text, text.get_rect(midtop=(w // 2, top)))
        hint = self.font.render(footer, True, pal.TEXT_DIM)
        screen.blit(hint, hint.get_rect(midtop=(w // 2, panel.bottom + 16)))
        return panel

    def draw_chronicle_page(self, screen: pygame.Surface, chronicle: Chronicle) -> None:
        """La página del jefe recién vencido, en medio de la partida."""
        level = chronicle.page
        if level is None:
            return
        halves = chronicle.page_halves
        heading = t("book.heart", halves=halves, total=len(STORY.heart_levels)) if halves else None
        title = t("book.page_title", level=level)
        self.draw_page(screen, title, chronicle.page_key, t("book.page_hint"), heading)

    def draw_book(self, screen: pygame.Surface, state: GameState) -> None:
        """El libro de guardia del menú: una página por vez, se hojea con las flechas."""
        book = state.book
        level = book.current
        position = t("book.position", index=book.selected + 1, total=len(book.items))
        title = f"{t('book.title')} · {position}"
        panel = self.draw_page(screen, title, page_text_key(level), t("book.hint"))
        label = self.font.render(t("book.page_title", level=level), True, pal.TEXT_DIM)
        screen.blit(label, label.get_rect(topright=(panel.right, panel.bottom + 50)))

    def draw_lanterns(self, screen: pygame.Surface, lit: int, top: int) -> pygame.Rect:
        """La fila de grandes faroles, centrada: encendidos a la izquierda. Devuelve su rect."""
        total = STORY.lantern_count
        step = LANTERN_ICON + LANTERN_GAP
        left = (screen.get_width() - total * step + LANTERN_GAP) // 2
        rects = [screen.blit(self._icons[i < lit], (left + i * step, top)) for i in range(total)]
        return rects[0].unionall(rects[1:])
