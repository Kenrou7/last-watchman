"""Capas de los que se mueven: enemigos (con los anillos de élite), chispas y el jugador."""

from collections.abc import Iterator

import pygame

from game.bosses.boss_defs import BOSS_KIND
from game.core.state import GameState
from game.entities.affix_defs import AFFIX_DEFS
from game.render.blits import Placed, sprite_blits
from game.render.frame import Renderer
from game.render.registries import PLAY_LAYERS, Layer

AFFIX_RING_START = 1.3  # radio del primer anillo de élite, en radios del enemigo
AFFIX_RING_GAP = 5  # px entre anillos de un élite con varios afijos


def draw_enemies(r: Renderer, screen: pygame.Surface, state: GameState) -> None:
    cx, cy = state.camera.x, state.camera.y
    sprites = r.sprites.enemies
    fight = state.boss_fight
    if fight is not None:
        sprites = {**sprites, BOSS_KIND: r.sprites.boss(fight.spec)}
    placed = ((sprites[e.kind], e.x - cx, e.y - cy, e.flash > 0) for e in state.enemies)
    size = screen.get_size()
    screen.fblits(sprite_blits(placed, *size) + sprite_blits(_affix_rings(r, state), *size))


def _affix_rings(r: Renderer, state: GameState) -> Iterator[Placed]:
    """Un anillo del color de cada afijo alrededor de cada élite: se ven de un vistazo."""
    cx, cy = state.camera.x, state.camera.y
    bank = r.sprites
    for e in state.enemies:
        for i, affix in enumerate(e.affixes):
            radius = round(e.radius * AFFIX_RING_START) + i * AFFIX_RING_GAP
            yield bank.affix_ring(radius, AFFIX_DEFS[affix].color), e.x - cx, e.y - cy, False


def draw_projectiles(r: Renderer, screen: pygame.Surface, state: GameState) -> None:
    cx, cy = state.camera.x, state.camera.y
    bank = r.sprites
    placed = ((bank.projectile(p.radius), p.x - cx, p.y - cy, False) for p in state.projectiles)
    screen.fblits(sprite_blits(placed, *screen.get_size()))


def draw_player(r: Renderer, screen: pygame.Surface, state: GameState) -> None:
    p = state.player
    px, py = state.camera.world_to_screen(p.x, p.y)
    # Parpadeo mientras está invulnerable
    hit = p.invulnerable_for > 0 and int(p.invulnerable_for * 20) % 2 == 0
    sprite = r.sprites.player
    screen.blit(sprite.flash if hit else sprite.image, sprite.topleft(px, py))


PLAY_LAYERS.register("enemies", Layer(40, draw_enemies))
PLAY_LAYERS.register("projectiles", Layer(80, draw_projectiles))
PLAY_LAYERS.register("player", Layer(90, draw_player))
