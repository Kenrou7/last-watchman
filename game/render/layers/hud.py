"""Capas sobre el mundo: viñeta de daño, HUD y avisos (victoria, jefe, corte, guardado)."""

import pygame

from game.core.state import GameState
from game.entities import entity_config
from game.render.boss import draw_boss_intro
from game.render.frame import Renderer
from game.render.hud import draw_checkpoint_notice, draw_hud
from game.render.level_break import draw_level_break
from game.render.registries import PLAY_LAYERS, Layer


def draw_hurt(r: Renderer, screen: pygame.Surface, state: GameState) -> None:
    """Viñeta roja al recibir daño: la superficie ya armada, solo cambia su opacidad."""
    alpha = state.hurt.alpha
    if alpha > 0:
        r.hurt.set_alpha(alpha)
        screen.blit(r.hurt, (0, 0))


def draw_status(r: Renderer, screen: pygame.Surface, state: GameState) -> None:
    draw_hud(screen, state, r.hud_text, r.sprites.coin(entity_config.COIN_RADIUS).image)


def draw_notices(r: Renderer, screen: pygame.Surface, state: GameState) -> None:
    """Avisos sobre el mundo: victoria, jefe, corte de nivel y punto de guardado."""
    if state.chronicle.animating:
        x, y = state.camera.world_to_screen(state.player.x, state.player.y)
        r.story.draw_victory(screen, state.chronicle, (round(x), round(y)))
    if state.boss_fight is not None:
        draw_boss_intro(screen, state.boss_fight, r.mid_font)
    if state.level_break.active:
        draw_level_break(screen, state.level_break, r.big_font)
    if state.checkpoint_notice > 0:
        draw_checkpoint_notice(screen, r.mid_font)


PLAY_LAYERS.register("hurt", Layer(200, draw_hurt))
PLAY_LAYERS.register("hud", Layer(210, draw_status))
PLAY_LAYERS.register("notices", Layer(230, draw_notices))
