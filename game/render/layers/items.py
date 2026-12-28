"""Capas de consumibles y cofres: en el piso, fila del HUD y flecha al cofre más cercano."""

import pygame

from game.core.state import GameState
from game.items.chest_marker import chest_marker
from game.items.items_config import ITEM_RADIUS
from game.render.blits import sprite_blits
from game.render.consumables import draw_consumable_hud
from game.render.frame import Renderer
from game.render.registries import PLAY_LAYERS, Layer


def draw_items_ground(r: Renderer, screen: pygame.Surface, state: GameState) -> None:
    """Cofres y consumibles sueltos, después de la luz: se ven siempre, como el botín."""
    cx, cy = state.camera.x, state.camera.y
    bank = r.sprites
    chests = ((bank.chest(c.radius), c.x - cx, c.y - cy, False) for c in state.chests)
    items = (
        (bank.consumable(i.kind, ITEM_RADIUS), i.x - cx, i.y - cy, False)
        for i in state.consumable_items
    )
    size = screen.get_size()
    screen.fblits(sprite_blits(chests, *size) + sprite_blits(items, *size))


def draw_items_hud(r: Renderer, screen: pygame.Surface, state: GameState) -> None:
    draw_consumable_hud(screen, state.inventory, r.sprites, r.hud_text, not state.touch.active)


def draw_chest_marker(r: Renderer, screen: pygame.Surface, state: GameState) -> None:
    p = state.player
    r.chest_marker.draw(screen, chest_marker(state.chests, state.camera, (p.x, p.y)))


PLAY_LAYERS.register("items_ground", Layer(75, draw_items_ground))
PLAY_LAYERS.register("items_hud", Layer(225, draw_items_hud))
PLAY_LAYERS.register("chest_marker", Layer(235, draw_chest_marker))
