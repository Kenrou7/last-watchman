"""Cartel de elección: recompensa de jefe, bendición, mejora de nivel o subida de habilidad."""

import pygame

from game.core.state import GameState
from game.i18n import t
from game.render import palette as pal
from game.render.frame import Renderer
from game.render.menus import draw_panel
from game.render.registries import PLAY_OVERLAYS, Overlay
from game.skills.reward import OfferKind
from game.ui.layout import upgrade_card_rects
from game.ui.touch import hint


def draw_upgrade_choice(r: Renderer, screen: pygame.Surface, state: GameState) -> None:
    choices = state.active_offer
    offer = choices.offer
    if offer is None:
        return
    screen.blit(r.choice_overlay, (0, 0))
    w, h = screen.get_size()
    title_text, hint_text = offer_texts(state)
    title = r.big_font.render(title_text, True, pal.ACCENT)
    screen.blit(title, title.get_rect(center=(w // 2, h // 2 - 150)))
    hint_surf = r.font.render(hint_text, True, pal.TEXT)
    screen.blit(hint_surf, hint_surf.get_rect(center=(w // 2, h // 2 - 95)))

    for i, (uid, rect) in enumerate(zip(offer, upgrade_card_rects(w, h, len(offer)), strict=True)):
        card = choices.card(uid)
        draw_panel(screen, rect, i == choices.selected)
        lines = [
            (r.font, f"[{i + 1}]"),
            (r.mid_font, card.title),
            (r.font, card.description),
            (r.font, card.level),
        ]
        y = rect.y + 22
        for font, text in lines:
            surf = font.render(text, True, pal.TEXT)
            screen.blit(surf, surf.get_rect(midtop=(rect.centerx, y)))
            y += surf.get_height() + 14


def offer_texts(state: GameState) -> tuple[str, str]:
    """Título y ayuda de la oferta en pantalla (jefe, bendición, mejora o subida de habilidad)."""
    reward = state.skill_reward
    if state.blessings.choosing and not reward.choosing:
        return t("blessing.title"), t("blessing.hint")
    if reward.choosing:
        if reward.kind is OfferKind.LEVEL:
            return t("skill_level_up.title"), hint(state.touch, "skill_level_up.hint")
        return t("boss_reward.title"), hint(state.touch, "boss_reward.hint")
    return t("level_up.title", count=state.pending_count), hint(state.touch, "level_up.hint")


# Se elige desde la pausa: va antes que ella (overlays.py).
PLAY_OVERLAYS.register("offer", Overlay(10, lambda s: s.choosing, draw_upgrade_choice))
