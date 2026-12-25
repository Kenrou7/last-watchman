"""Dibujado de la pantalla "Novedades": título, lista recorrible, "Volver" y ayuda.

Lo único que guarda en el estado es hasta dónde se puede recorrer (`max_scroll`): depende
de cuánto ocupa el texto con la fuente, y solo se sabe acá.
"""

import pygame

from game import i18n
from game.core import config
from game.core.state import GameState
from game.i18n import t
from game.news import news_defs
from game.news.news_lines import BULLET, DisplayLine, LineKind, build_lines, clamp_scroll
from game.render import palette as pal
from game.render.menus import Fonts, draw_panel
from game.ui import ui_config
from game.ui.layout import news_back_rect, news_list_rect
from game.ui.touch import hint

ITEM_INDENT = 16  # px de las viñetas respecto de los títulos de grupo

# Las últimas líneas cortadas y con qué se cortaron: cortar palabras con la fuente en cada
# frame crece con cada salida, y la lista solo cambia con el idioma (o las novedades, en tests).
_cache: list[tuple[object, str, int, list[DisplayLine]]] = []


def _lines(fonts: Fonts, lang: str, max_text: int) -> list[DisplayLine]:
    news = news_defs.NEWS
    if _cache and _cache[0][0] is news and _cache[0][1:3] == (lang, max_text):
        return _cache[0][3]
    measure = fonts.small.size
    lines = build_lines(news, lang, max_text, lambda s: measure(s)[0])
    _cache[:] = [(news, lang, max_text, lines)]
    return lines


def _draw_line(
    screen: pygame.Surface, line: DisplayLine, x: int, y: int, fonts: Fonts, bullet_w: int
) -> None:
    """Una línea con el estilo de su tipo: fecha grande, grupo dorado, cambios con viñeta."""
    if line.kind is LineKind.DATE:
        surf = fonts.mid.render(line.text, True, pal.ACCENT)
    elif line.kind is LineKind.GROUP:
        surf = fonts.small.render(line.text, True, pal.GOLD)
    elif line.kind is LineKind.SPACE:
        return
    else:
        x += ITEM_INDENT
        if line.kind is LineKind.ITEM:
            screen.blit(fonts.small.render(BULLET, True, pal.TEXT_DIM), (x, y))
        x += bullet_w
        surf = fonts.small.render(line.text, True, pal.TEXT)
    screen.blit(surf, (x, y + (ui_config.NEWS_LINE_H - surf.get_height()) // 2))


def _draw_scrollbar(screen: pygame.Surface, area: pygame.Rect, scroll: int, total: int) -> None:
    """Una barra fina a la derecha de la lista: dónde se está dentro del total."""
    visible = ui_config.NEWS_VISIBLE_LINES
    if total <= visible:
        return
    thumb_h = max(24, area.height * visible // total)
    top = area.top + (area.height - thumb_h) * scroll // (total - visible)
    bar = pygame.Rect(area.right + 12, top, ui_config.NEWS_SCROLLBAR_W, thumb_h)
    pygame.draw.rect(screen, pal.PANEL_EDGE, bar, border_radius=3)


def draw_news(screen: pygame.Surface, state: GameState, fonts: Fonts) -> None:
    view = state.news_view
    width = screen.get_width()
    title = fonts.big.render(t("news.title"), True, pal.ACCENT)
    screen.blit(title, title.get_rect(center=(width // 2, 70)))

    area = news_list_rect(width)
    bullet_w = fonts.small.size(BULLET)[0]
    max_text = area.width - ITEM_INDENT
    lines = _lines(fonts, i18n.language(), max_text)
    visible = ui_config.NEWS_VISIBLE_LINES
    view.max_scroll = max(0, len(lines) - visible)
    view.scroll = clamp_scroll(view.scroll, len(lines), visible)

    screen.set_clip(area)
    for i, line in enumerate(lines[view.scroll : view.scroll + visible]):
        _draw_line(screen, line, area.left, area.top + i * ui_config.NEWS_LINE_H, fonts, bullet_w)
    screen.set_clip(None)
    _draw_scrollbar(screen, area, view.scroll, len(lines))

    back = news_back_rect(width)
    draw_panel(screen, back, True)
    label = fonts.mid.render(t("news.back"), True, pal.TEXT)
    screen.blit(label, label.get_rect(center=back.center))
    footer = fonts.small.render(hint(state.touch, "news.hint"), True, pal.TEXT_DIM)
    screen.blit(footer, footer.get_rect(center=(width // 2, config.SCREEN_HEIGHT - 30)))
