"""Dibujado: lee el estado y pinta la pantalla. No modifica el estado."""

import pygame

from game import config
from game.state import GameState


class Renderer:
    def __init__(self):
        self.font = pygame.font.Font(None, config.FONT_SIZE)
        self.hello = self.font.render(config.HELLO_TEXT, True, config.TEXT_COLOR)

    def draw(self, screen: pygame.Surface, state: GameState) -> None:
        screen.fill(config.BACKGROUND_COLOR)
        rect = self.hello.get_rect(center=screen.get_rect().center)
        screen.blit(self.hello, rect)
