"""Capas del escenario: suelo, obstáculos y la luz del farol."""

import math

import pygame

from game.core.state import GameState
from game.render import palette as pal
from game.render import render_config
from game.render.art.obstacles import obstacle_surface
from game.render.frame import Renderer
from game.render.registries import PLAY_LAYERS, Layer
from game.render.scene import light_layout, visible_tiles
from game.world.obstacles import Obstacle, ObstacleMap


def draw_ground(r: Renderer, screen: pygame.Surface, state: GameState) -> None:
    cam = state.camera
    size = screen.get_size()
    map_rect = pygame.Rect(-math.floor(cam.x), -math.floor(cam.y), state.map_w, state.map_h)
    if not map_rect.contains(screen.get_rect()):
        screen.fill(pal.NIGHT)
    tiles = visible_tiles(
        cam.x,
        cam.y,
        size,
        (state.map_w, state.map_h),
        render_config.GROUND_TILE,
        render_config.GROUND_VARIANTS,
    )
    for tl in tiles:
        screen.blit(r.tiles[tl.variant], tl.dest, (0, 0, *tl.size))
    pygame.draw.rect(screen, pal.MAP_BORDER, map_rect, 6)


class ObstacleLayer:
    """Imágenes de los obstáculos de la partida actual, armadas la primera vez que se ven."""

    def __init__(self) -> None:
        self._map: ObstacleMap | None = None
        self._art: dict[Obstacle, pygame.Surface] = {}

    def draw(self, _r: Renderer, screen: pygame.Surface, state: GameState) -> None:
        if state.obstacles is not self._map:  # partida nueva: otro mapa
            self._map = state.obstacles
            self._art.clear()
        cam = state.camera
        art = self._art
        for ob in state.obstacles.visible(cam.x, cam.y, *screen.get_size()):
            surf = art.get(ob)
            if surf is None:
                surf = art[ob] = obstacle_surface(ob)
            bx, by, _, _ = ob.bounds
            screen.blit(surf, (round(bx - cam.x), round(by - cam.y)))


def draw_light(r: Renderer, screen: pygame.Surface, state: GameState) -> None:
    center = state.camera.world_to_screen(state.player.x, state.player.y)
    dest, strips = light_layout(center, screen.get_size(), r.light.get_size())
    screen.blit(r.light, dest, special_flags=pygame.BLEND_RGB_MULT)
    for strip in strips:
        screen.fill(pal.FOG, strip, special_flags=pygame.BLEND_RGB_MULT)


PLAY_LAYERS.register("ground", Layer(10, draw_ground))
PLAY_LAYERS.register("obstacles", Layer(20, ObstacleLayer().draw))
PLAY_LAYERS.register("light", Layer(50, draw_light))
