"""Dibujado: lee el estado y pinta la pantalla. No modifica el estado."""

import math

import pygame

from game import config
from game.state import GameState


class Renderer:
    def __init__(self):
        self.font = pygame.font.Font(None, config.FONT_SIZE)
        self.hello = self.font.render(config.HELLO_TEXT, True, config.TEXT_COLOR)

    def draw(self, screen: pygame.Surface, state: GameState) -> None:
        cam = state.camera
        screen.fill(config.OUT_OF_MAP_COLOR)
        map_rect = pygame.Rect(-cam.x, -cam.y, state.map_w, state.map_h)
        screen.fill(config.BACKGROUND_COLOR, map_rect.clip(screen.get_rect()))
        self._draw_grid(screen, state)
        pygame.draw.rect(screen, config.MAP_BORDER_COLOR, map_rect, 3)

        px, py = cam.world_to_screen(state.player.x, state.player.y)
        pygame.draw.circle(screen, config.PLAYER_COLOR, (round(px), round(py)), state.player.radius)

        screen.blit(self.hello, (12, 10))

    def _draw_grid(self, screen: pygame.Surface, state: GameState) -> None:
        # Solo las líneas visibles: costo constante sin importar el tamaño del mapa.
        cam, g = state.camera, config.GRID_SIZE
        w, h = screen.get_size()
        top = max(0, -cam.y)
        bottom = min(h, state.map_h - cam.y)
        left = max(0, -cam.x)
        right = min(w, state.map_w - cam.x)
        x = math.ceil(max(cam.x, 0) / g) * g
        while x - cam.x <= right and x <= state.map_w:
            sx = x - cam.x
            pygame.draw.line(screen, config.GRID_COLOR, (sx, top), (sx, bottom))
            x += g
        y = math.ceil(max(cam.y, 0) / g) * g
        while y - cam.y <= bottom and y <= state.map_h:
            sy = y - cam.y
            pygame.draw.line(screen, config.GRID_COLOR, (left, sy), (right, sy))
            y += g
