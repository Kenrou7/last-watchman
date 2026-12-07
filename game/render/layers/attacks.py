"""Capas de peligro: marcador del jefe y avisos y proyectiles enemigos."""

import pygame

from game.bosses.marker import boss_marker
from game.core.state import GameState
from game.render.blits import sprite_blits
from game.render.boss import hazard_sprites
from game.render.frame import Renderer
from game.render.registries import PLAY_LAYERS, Layer


def draw_boss_marker(r: Renderer, screen: pygame.Surface, state: GameState) -> None:
    """Flecha o aura que delata al jefe fuera de la vista o en la niebla."""
    fight, p = state.boss_fight, state.player
    r.boss_marker.draw(screen, fight, boss_marker(fight, state.camera, (p.x, p.y)))


def draw_enemy_attacks(r: Renderer, screen: pygame.Surface, state: GameState) -> None:
    """Avisos y proyectiles enemigos, después de la luz: se ven siempre (docs/estetica.md)."""
    cx, cy = state.camera.x, state.camera.y
    bank = r.sprites
    warnings = (
        (bank.attack_warning(e.radius), e.x - cx, e.y - cy, False)
        for e in state.enemies
        if e.windup > 0
    )
    bolts = (
        (bank.enemy_projectile(p.radius), p.x - cx, p.y - cy, False)
        for p in state.enemy_projectiles
    )
    fight = state.boss_fight
    hazards = hazard_sprites(fight.hazards if fight else (), bank, cx, cy)
    blasts = (
        (bank.hazard(b.radius, True, b.warning), b.x - cx, b.y - cy, False)
        for b in state.horde.blasts
    )
    size = screen.get_size()
    blits = sprite_blits(hazards, *size) + sprite_blits(blasts, *size)
    blits += sprite_blits(warnings, *size)
    screen.fblits(blits + sprite_blits(bolts, *size))


PLAY_LAYERS.register("boss_marker", Layer(60, draw_boss_marker))
PLAY_LAYERS.register("enemy_attacks", Layer(110, draw_enemy_attacks))
