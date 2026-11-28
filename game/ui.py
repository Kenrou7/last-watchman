"""Layout de UI compartido entre el dibujado y el manejo de clics."""

import pygame

from game import config


def upgrade_card_rects(screen_w: int, screen_h: int, n: int) -> list[pygame.Rect]:
    w, h, gap = config.UPGRADE_CARD_W, config.UPGRADE_CARD_H, config.UPGRADE_CARD_GAP
    total = n * w + (n - 1) * gap
    left = (screen_w - total) // 2
    top = (screen_h - h) // 2 + 30
    return [pygame.Rect(left + i * (w + gap), top, w, h) for i in range(n)]
