"""Submenús del menú de inicio (Historia, Opciones): sobre el mismo fondo del menú."""

import pygame

from game.core.state import GameState
from game.render.frame import LANTERNS_TOP, Renderer
from game.render.registries import SCENE_DRAW
from game.render.scenes.title import backdrop
from game.render.submenu import draw_submenu
from game.ui.submenu_view import SubmenuScreen


def draw_submenu_screen(r: Renderer, screen: pygame.Surface, state: GameState) -> None:
    backdrop(r, screen, state)
    draw_submenu(screen, state, r.fonts)
    r.story.draw_lanterns(screen, state.lanterns, LANTERNS_TOP)


SCENE_DRAW.register(SubmenuScreen.SUBMENU, draw_submenu_screen)
