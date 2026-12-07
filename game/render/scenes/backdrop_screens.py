"""Pantallas sobre el fondo fijo: tienda, "¿Partida nueva?", intro y libro de guardia."""

import pygame

from game.core.state import GameState
from game.render.frame import Renderer
from game.render.menus import draw_confirm_new
from game.render.registries import SCENE_DRAW
from game.render.shop import draw_shop
from game.ui.menu import Screen


def draw_shop_screen(r: Renderer, screen: pygame.Surface, state: GameState) -> None:
    screen.blit(r.backdrop, (0, 0))
    draw_shop(screen, state, r.big_font, r.font)


def draw_confirm_screen(r: Renderer, screen: pygame.Surface, state: GameState) -> None:
    screen.blit(r.backdrop, (0, 0))
    draw_confirm_new(screen, state, r.fonts)


def draw_intro_screen(r: Renderer, screen: pygame.Surface, state: GameState) -> None:
    screen.blit(r.backdrop, (0, 0))
    r.intro.draw(screen, state.intro)


def draw_book_screen(r: Renderer, screen: pygame.Surface, state: GameState) -> None:
    screen.blit(r.backdrop, (0, 0))
    r.story.draw_book(screen, state)


SCENE_DRAW.register(Screen.SHOP, draw_shop_screen)
SCENE_DRAW.register(Screen.CONFIRM_NEW, draw_confirm_screen)
SCENE_DRAW.register(Screen.INTRO, draw_intro_screen)
SCENE_DRAW.register(Screen.BOOK, draw_book_screen)
