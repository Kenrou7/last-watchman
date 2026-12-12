"""Menú de inicio y final: con el juego completado, sobre el alba."""

import pygame

from game.core.state import GameState
from game.render.frame import LANTERNS_TOP, Renderer
from game.render.menus import draw_main_menu
from game.render.registries import SCENE_DRAW
from game.ui.menu import Screen


def _backdrop(r: Renderer, screen: pygame.Surface, state: GameState) -> None:
    screen.blit(r.dawn_backdrop if state.profile.completed else r.backdrop, (0, 0))


def draw_menu(r: Renderer, screen: pygame.Surface, state: GameState) -> None:
    _backdrop(r, screen, state)
    draw_main_menu(screen, state, r.fonts, r.hero, r.menu_text)
    r.story.draw_lanterns(screen, state.lanterns, LANTERNS_TOP)


def draw_finale(r: Renderer, screen: pygame.Surface, state: GameState) -> None:
    _backdrop(r, screen, state)
    r.intro.draw(screen, state.finale)


SCENE_DRAW.register(Screen.MENU, draw_menu)
SCENE_DRAW.register(Screen.FINALE, draw_finale)
