"""Layout de UI compartido entre el dibujado y el manejo de clics."""

import pygame

from game import config


def upgrade_card_rects(screen_w: int, screen_h: int, n: int) -> list[pygame.Rect]:
    w, h, gap = config.UPGRADE_CARD_W, config.UPGRADE_CARD_H, config.UPGRADE_CARD_GAP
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
    row = (config.SHOP_ROW_W, config.SHOP_ROW_H, config.SHOP_ROW_GAP)
    return _column_rects(screen_w, screen_h, n, row)


def menu_button_rects(screen_w: int, screen_h: int, n: int) -> list[pygame.Rect]:
    """Botones del menú de inicio y de la pausa."""
    row = (config.MENU_BUTTON_W, config.MENU_BUTTON_H, config.MENU_BUTTON_GAP)
    return _column_rects(screen_w, screen_h, n, row)


def shop_back_rect(screen_w: int, screen_h: int, n: int) -> pygame.Rect:
    """Botón "Volver" debajo de las filas de la tienda (para mouse y celular)."""
    w, h = config.SHOP_BACK_BUTTON
    rect = pygame.Rect(0, 0, w, h)
    rect.midtop = (screen_w // 2, shop_row_rects(screen_w, screen_h, n)[-1].bottom + 20)
    return rect
