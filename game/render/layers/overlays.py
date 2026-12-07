"""Carteles sobre la partida: "Caíste", pausa, bienvenida a las habilidades y página del libro.

La elección de mejoras está en offer.py. Prioridad (`order`): se dibuja el primero activo.
"""

import pygame

from game.core.state import GameState
from game.render.frame import LANTERNS_TOP, Renderer
from game.render.menus import draw_game_over, draw_pause
from game.render.registries import PLAY_OVERLAYS, Overlay
from game.render.skills import draw_welcome


def draw_fallen(r: Renderer, screen: pygame.Surface, state: GameState) -> None:
    screen.blit(r.overlay, (0, 0))
    draw_game_over(screen, state, r.fonts)


def draw_paused(r: Renderer, screen: pygame.Surface, state: GameState) -> None:
    screen.blit(r.overlay, (0, 0))
    draw_pause(screen, state, r.fonts)
    r.story.draw_lanterns(screen, state.lanterns, LANTERNS_TOP)


def draw_welcoming(r: Renderer, screen: pygame.Surface, state: GameState) -> None:
    screen.blit(r.choice_overlay, (0, 0))
    draw_welcome(screen, state, r.fonts)


def draw_reading(r: Renderer, screen: pygame.Surface, state: GameState) -> None:
    screen.blit(r.choice_overlay, (0, 0))
    r.story.draw_chronicle_page(screen, state.chronicle)


PLAY_OVERLAYS.register("game_over", Overlay(0, lambda s: s.game_over, draw_fallen))
# 10: la elección de mejoras (offer.py), que se abre desde la pausa y va antes que ella.
PLAY_OVERLAYS.register("pause", Overlay(20, lambda s: s.paused, draw_paused))
PLAY_OVERLAYS.register("welcome", Overlay(30, lambda s: s.welcoming, draw_welcoming))
PLAY_OVERLAYS.register("page", Overlay(40, lambda s: s.reading, draw_reading))
