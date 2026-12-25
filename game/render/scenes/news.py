"""Pantalla "Novedades" sobre el fondo fijo."""

import pygame

from game.core.state import GameState
from game.news.news_view import NewsScreen
from game.render.frame import Renderer
from game.render.news import draw_news
from game.render.registries import SCENE_DRAW


def draw_news_screen(r: Renderer, screen: pygame.Surface, state: GameState) -> None:
    screen.blit(r.backdrop, (0, 0))
    draw_news(screen, state, r.fonts)


SCENE_DRAW.register(NewsScreen.NEWS, draw_news_screen)
