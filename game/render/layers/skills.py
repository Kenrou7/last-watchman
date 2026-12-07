"""Capas de las habilidades: charcos de fuego en el piso, efectos y los íconos del HUD."""

import pygame

from game.core.state import GameState
from game.render.frame import Renderer
from game.render.registries import PLAY_LAYERS, Layer
from game.render.skills import draw_skill_hud


def draw_skill_ground(r: Renderer, screen: pygame.Surface, state: GameState) -> None:
    r.skill_fx.draw_ground(screen, state.skill_field, (state.camera.x, state.camera.y))


def draw_skill_fx(r: Renderer, screen: pygame.Surface, state: GameState) -> None:
    r.skill_fx.draw(screen, state.skill_field, (state.camera.x, state.camera.y))


def draw_skill_icons(r: Renderer, screen: pygame.Surface, state: GameState) -> None:
    draw_skill_hud(screen, state.skills, r.font)


PLAY_LAYERS.register("skill_ground", Layer(30, draw_skill_ground))
PLAY_LAYERS.register("skill_fx", Layer(100, draw_skill_fx))
PLAY_LAYERS.register("skill_hud", Layer(220, draw_skill_icons))
