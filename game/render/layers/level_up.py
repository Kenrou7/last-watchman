"""Capa de subir de nivel: anillo y "¡Nivel N!" sobre el jugador, debajo de la viñeta."""

import pygame

from game.core.state import GameState
from game.render.frame import Renderer
from game.render.registries import PLAY_LAYERS, Layer


def draw_level_up(r: Renderer, screen: pygame.Surface, state: GameState) -> None:
    x, y = state.camera.world_to_screen(state.player.x, state.player.y)
    r.level_up.draw(screen, state.level_fx, (round(x), round(y)))


PLAY_LAYERS.register("level_up", Layer(150, draw_level_up))
