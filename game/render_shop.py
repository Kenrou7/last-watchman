"""Dibujado de la pantalla de tienda (mejoras permanentes). No modifica el estado."""

import pygame

from game import palette as pal
from game.i18n import t
from game.render_menus import draw_panel
from game.shop import can_buy, level_of, next_cost
from game.shop_defs import SHOP_DEFS
from game.state import GameState
from game.ui import shop_row_rects


def shop_row_lines(state: GameState, item_id: str) -> tuple[str, str]:
    """Texto de la fila: (nombre y descripción, nivel y costo)."""
    d = SHOP_DEFS[item_id]
    level = level_of(state.profile, item_id)
    cost = next_cost(state.profile, item_id)
    price = t("shop.maxed") if cost is None else t("shop.cost", cost=cost)
    name = t(f"shop.{item_id}.name")
    desc = t(f"shop.{item_id}.desc", value=d.value)
    return f"{name} · {desc}", f"{t('shop.level', level=level, max=d.max_level)}   {price}"


def draw_shop(
    screen: pygame.Surface, state: GameState, title_font: pygame.font.Font, font: pygame.font.Font
) -> None:
    w, h = screen.get_size()
    shop = state.shop
    rects = shop_row_rects(w, h, len(shop.items))
    title = title_font.render(t("shop.title"), True, pal.ACCENT)
    screen.blit(title, title.get_rect(midbottom=(w // 2, rects[0].top - 60)))
    coins = font.render(t("menu.coins", coins=state.total_coins), True, pal.GOLD)
    screen.blit(coins, coins.get_rect(midbottom=(w // 2, rects[0].top - 20)))

    for i, (item_id, rect) in enumerate(zip(shop.items, rects, strict=True)):
        maxed = next_cost(state.profile, item_id) is None
        draw_panel(screen, rect, i == shop.selected, pal.PANEL_MAXED if maxed else pal.PANEL)
        affordable = maxed or can_buy(state.profile, item_id)
        color = pal.TEXT if affordable else pal.TEXT_DIM
        top, bottom = shop_row_lines(state, item_id)
        for text, y in ((f"[{i + 1}] {top}", rect.y + 12), (bottom, rect.y + 40)):
            surf = font.render(text, True, color)
            screen.blit(surf, (rect.x + 18, y))

    hint = font.render(t("shop.hint"), True, pal.TEXT)
    screen.blit(hint, hint.get_rect(midtop=(w // 2, rects[-1].bottom + 24)))
