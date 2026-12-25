"""Layout de UI compartido entre el dibujado y el manejo de clics."""

import pygame

from game.ui import ui_config


def upgrade_card_rects(screen_w: int, screen_h: int, n: int) -> list[pygame.Rect]:
    w, h, gap = ui_config.UPGRADE_CARD_W, ui_config.UPGRADE_CARD_H, ui_config.UPGRADE_CARD_GAP
    total = n * w + (n - 1) * gap
    left = (screen_w - total) // 2
    top = (screen_h - h) // 2 + 30
    return [pygame.Rect(left + i * (w + gap), top, w, h) for i in range(n)]


def _column_rects(
    screen_w: int, screen_h: int, n: int, row: tuple[int, int, int]
) -> list[pygame.Rect]:
    """`n` filas (ancho, alto, separación) apiladas y centradas, un poco abajo del centro."""
    w, h, gap = row
    total = n * h + (n - 1) * gap
    left = (screen_w - w) // 2
    top = (screen_h - total) // 2 + 20
    return [pygame.Rect(left, top + i * (h + gap), w, h) for i in range(n)]


def shop_row_rects(screen_w: int, screen_h: int, n: int) -> list[pygame.Rect]:
    row = (ui_config.SHOP_ROW_W, ui_config.SHOP_ROW_H, ui_config.SHOP_ROW_GAP)
    return _column_rects(screen_w, screen_h, n, row)


def menu_button_rects(screen_w: int, screen_h: int, n: int) -> list[pygame.Rect]:
    """Botones de la pausa y de "¿Partida nueva?", centrados."""
    row = (ui_config.MENU_BUTTON_W, ui_config.MENU_BUTTON_H, ui_config.MENU_BUTTON_GAP)
    return _column_rects(screen_w, screen_h, n, row)


def main_menu_rects(screen_w: int, screen_h: int, n: int) -> list[pygame.Rect]:
    """Botones del menú de inicio: anclados abajo, así el sereno y el título siempre entran."""
    w, h, gap = (
        ui_config.MENU_BUTTON_W,
        ui_config.MAIN_MENU_BUTTON_H,
        ui_config.MAIN_MENU_BUTTON_GAP,
    )
    left = (screen_w - w) // 2
    hints = ui_config.MAIN_MENU_HINT_GAP + ui_config.MAIN_MENU_HINT_LINE
    top = screen_h - hints - ui_config.MAIN_MENU_BOTTOM_AIR - n * h - (n - 1) * gap
    return [pygame.Rect(left, top + i * (h + gap), w, h) for i in range(n)]


def main_menu_hint_ys(buttons_bottom: int) -> tuple[int, int]:
    """Centro vertical de las dos líneas de ayuda debajo de los botones del menú de inicio."""
    first = buttons_bottom + ui_config.MAIN_MENU_HINT_GAP
    return first, first + ui_config.MAIN_MENU_HINT_LINE


def shop_back_rect(screen_w: int, screen_h: int, n: int) -> pygame.Rect:
    """Botón "Volver" debajo de las filas de la tienda (para mouse y celular)."""
    w, h = ui_config.SHOP_BACK_BUTTON
    rect = pygame.Rect(0, 0, w, h)
    rect.midtop = (screen_w // 2, shop_row_rects(screen_w, screen_h, n)[-1].bottom + 20)
    return rect


def save_code_rects(screen_w: int, _screen_h: int, n: int) -> list[pygame.Rect]:
    """Botones de "Guardado": una fila centrada arriba, así abajo queda lugar para el código."""
    w, h, gap = ui_config.SAVE_BUTTON
    left = (screen_w - (n * w + (n - 1) * gap)) // 2
    return [pygame.Rect(left + i * (w + gap), ui_config.SAVE_BUTTONS_TOP, w, h) for i in range(n)]


def news_list_rect(screen_w: int) -> pygame.Rect:
    """Donde se ven las líneas de las novedades: centrada, de arriba a abajo."""
    height = ui_config.NEWS_VISIBLE_LINES * ui_config.NEWS_LINE_H
    width = ui_config.NEWS_LIST_W
    return pygame.Rect((screen_w - width) // 2, ui_config.NEWS_LIST_TOP, width, height)


def news_back_rect(screen_w: int) -> pygame.Rect:
    """Botón "Volver" de las novedades (para mouse y celular)."""
    w, h = ui_config.NEWS_BACK_BUTTON
    return pygame.Rect((screen_w - w) // 2, ui_config.NEWS_BACK_TOP, w, h)


def consent_rects(screen_w: int, _screen_h: int, n: int) -> list[pygame.Rect]:
    """Botones del permiso de métricas: una fila centrada debajo de la pregunta."""
    w, h, gap = ui_config.CONSENT_BUTTON
    left = (screen_w - (n * w + (n - 1) * gap)) // 2
    return [
        pygame.Rect(left + i * (w + gap), ui_config.CONSENT_BUTTONS_TOP, w, h) for i in range(n)
    ]
