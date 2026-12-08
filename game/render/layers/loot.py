"""Capa del botín en el piso: almas (gemas de XP) y oro viejo."""

import pygame

from game.core.state import GameState
from game.render.blits import sprite_blits
from game.render.frame import Renderer
from game.render.registries import PLAY_LAYERS, Layer


def draw_loot(r: Renderer, screen: pygame.Surface, state: GameState) -> None:
    cx, cy = state.camera.x, state.camera.y
    bank = r.sprites
    gems = ((bank.gem(g.radius, g.value > 1), g.x - cx, g.y - cy, False) for g in state.gems)
    coins = ((bank.coin(c.radius), c.x - cx, c.y - cy, False) for c in state.coins)
    size = screen.get_size()
    screen.fblits(sprite_blits(gems, *size) + sprite_blits(coins, *size))


PLAY_LAYERS.register("loot", Layer(70, draw_loot))
