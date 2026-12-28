"""Dibujado de la pantalla de tienda (mejoras permanentes). No modifica el estado."""

import pygame

from game.core.state import GameState
from game.i18n import t
from game.progression.shop import can_buy, level_of, next_cost
from game.progression.shop_defs import SHOP_DEFS
from game.render import palette as pal
from game.render.menus import draw_panel
from game.ui import ui_config
from game.ui.layout import shop_back_rect, shop_row_rects
from game.ui.numbers import compact
from game.ui.shop_nav import back_selected
from game.ui.touch import hint


def shop_row_lines(state: GameState, item_id: str) -> tuple[str, str]:
    """Texto de la fila: (nombre y descripción, nivel y costo)."""
    d = SHOP_DEFS[item_id]
    level = level_of(state.profile, item_id)
    cost = compact(next_cost(state.profile, item_id))
    name = t(f"shop.{item_id}.name")
    desc = t(f"shop.{item_id}.desc", value=d.value)
    return f"{name} · {desc}", f"{t('shop.level', level=level)}   {t('shop.cost', cost=cost)}"


def shop_row_colors(can_afford: bool) -> tuple[pal.Color, pal.Color]:
    """Colores de las dos líneas de una fila: si no alcanza, el costo va en rojo apagado."""
    if can_afford:
        return pal.TEXT, pal.TEXT
    return pal.TEXT_DIM, pal.TEXT_LOCKED


def draw_shop(
    screen: pygame.Surface, state: GameState, title_font: pygame.font.Font, font: pygame.font.Font
) -> None:
    w, h = screen.get_size()
    shop = state.shop
    rects = shop_row_rects(w, h, len(shop.items))
    title = title_font.render(t("shop.title"), True, pal.ACCENT)
    screen.blit(title, title.get_rect(midbottom=(w // 2, rects[0].top - 60)))
    coins = font.render(t("menu.coins", coins=compact(state.total_coins)), True, pal.GOLD)
    screen.blit(coins, coins.get_rect(midbottom=(w // 2, rects[0].top - 20)))

    for i, (item_id, rect) in enumerate(zip(shop.items, rects, strict=True)):
        draw_panel(screen, rect, i == shop.selected, pal.PANEL)
        colors = shop_row_colors(can_buy(state.profile, item_id))
        top, bottom = shop_row_lines(state, item_id)
        lines = ((f"[{i + 1}] {top}", rect.y + 12), (bottom, rect.y + 40))
        for (text, y), color in zip(lines, colors, strict=True):
            surf = font.render(text, True, color)
            screen.blit(surf, (rect.x + ui_config.SHOP_ROW_PADDING, y))

    back = shop_back_rect(w, h, len(shop.items))
    draw_panel(screen, back, back_selected(shop), pal.PANEL)
    label = font.render(t("shop.back"), True, pal.TEXT)
    screen.blit(label, label.get_rect(center=back.center))
    key = "shop.hint_run" if state.shop_in_run else "shop.hint"
    hint_surf = font.render(hint(state.touch, key), True, pal.TEXT)
    screen.blit(hint_surf, hint_surf.get_rect(midtop=(w // 2, back.bottom + 20)))
