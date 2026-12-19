"""Pantalla "Guardado" sobre el fondo fijo."""

import pygame

from game.core.save_transfer_view import SaveScreen
from game.core.state import GameState
from game.render.frame import Renderer
from game.render.registries import SCENE_DRAW
from game.render.save_code import draw_save_code


def draw_save_code_screen(r: Renderer, screen: pygame.Surface, state: GameState) -> None:
    screen.blit(r.backdrop, (0, 0))
    draw_save_code(screen, state, r.fonts)


SCENE_DRAW.register(SaveScreen.SAVE_CODE, draw_save_code_screen)
