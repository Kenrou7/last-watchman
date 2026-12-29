"""Dibujado: lee el estado y pinta la pantalla. No modifica el estado.

Todo lo que se ve está pre-renderizado al crear el `Renderer` (sprites, tiles de
suelo, luz del farol; los obstáculos, la primera vez que entran en pantalla);
por frame solo se blitea. Cada pantalla se dibuja desde su módulo de
game/render/scenes/ y la partida, por capas de game/render/layers/ (registros en
game/render/registries.py). Acá quedan los recursos compartidos y lo que va
encima de todo: controles táctiles, el cartel del tutorial y modo debug.
"""

import pygame

from game.core import config
from game.core.state import GameState
from game.render import palette as pal
from game.render import render_config
from game.render.art.items import sereno
from game.render.art.world import ground_tile, hurt_vignette, light_map
from game.render.boss import BossMarkerRenderer
from game.render.consumables import ChestMarkerRenderer
from game.render.debug import draw_debug
from game.render.debug_panels import draw_debug_panels
from game.render.intro import IntroRenderer
from game.render.level_up import LevelUpRenderer
from game.render.menus import Fonts
from game.render.offer_cards import OfferCardRenderer
from game.render.outline import OutlinedTextCache
from game.render.registries import SCENE_DRAW
from game.render.scene import visible_tiles
from game.render.skills import SkillFxRenderer
from game.render.sprites import SpriteBank
from game.render.story import StoryRenderer
from game.render.touch import TouchRenderer
from game.render.tutorial import draw_tutorial
from game.ui.menu import Screen

MENU_HERO_RADIUS = 34  # el sereno grande del menú de inicio
LANTERNS_TOP = 8  # px de la fila de grandes faroles al borde de arriba (menú y pausa)


def _overlay(size: tuple[int, int], color: pal.ColorA) -> pygame.Surface:
    surf = pygame.Surface(size, pygame.SRCALPHA)
    surf.fill(color)
    return surf


class Renderer:
    def __init__(self) -> None:
        size = (config.SCREEN_WIDTH, config.SCREEN_HEIGHT)
        self.font = pygame.font.Font(None, config.FONT_SIZE)
        self.big_font = pygame.font.Font(None, config.BIG_FONT_SIZE)
        self.mid_font = pygame.font.Font(None, config.MID_FONT_SIZE)
        self.fonts = Fonts(self.font, self.mid_font, self.big_font)
        self.hud_text = OutlinedTextCache(self.font)  # textos del HUD, armados solo al cambiar
        self.menu_text = OutlinedTextCache(self.font)  # subtítulo y monedas del menú
        self.overlay = _overlay(size, pal.OVERLAY)
        self.choice_overlay = _overlay(size, pal.CHOICE_OVERLAY)
        self.sprites = SpriteBank()
        has_display = pygame.display.get_surface() is not None
        self.tiles = [
            ground_tile(render_config.GROUND_TILE, seed)
            for seed in range(render_config.GROUND_VARIANTS)
        ]
        self.light = light_map(size, render_config.LIGHT_RADIUS, render_config.LIGHT_FALLOFF)
        self.hurt = hurt_vignette(size, pal.HURT_VIGNETTE, render_config.HURT_VIGNETTE_INNER)
        if has_display:
            self.tiles = [t.convert() for t in self.tiles]
            self.light = self.light.convert()
            self.hurt = self.hurt.convert_alpha()
        self.backdrop = self._menu_backdrop(size)
        # Final y menú con el juego completado. Superficie nueva y no copy(): la copia sale
        # con alfa y, al blitearla, no taparía lo que había en pantalla.
        self.dawn_backdrop = pygame.Surface(size)
        self.dawn_backdrop.blit(self.backdrop, (0, 0))
        self.dawn_backdrop.fill(pal.DAWN, special_flags=pygame.BLEND_RGB_ADD)
        self.hero = sereno(MENU_HERO_RADIUS)
        self.skill_fx = SkillFxRenderer()
        self.intro = IntroRenderer(self.mid_font, self.font)
        self.story = StoryRenderer(self.font, self.mid_font)
        self.touch = TouchRenderer()
        self.boss_marker = BossMarkerRenderer()
        self.chest_marker = ChestMarkerRenderer()
        self.level_up = LevelUpRenderer(self.mid_font)
        self.offer_cards = OfferCardRenderer(self.font, self.mid_font)

    def _menu_backdrop(self, size: tuple[int, int]) -> pygame.Surface:
        """Fondo fijo de menús: el mismo suelo bajo la luz del farol, armado una vez."""
        surf = pygame.Surface(size)
        tile = render_config.GROUND_TILE
        for tl in visible_tiles(0, 0, size, size, tile, render_config.GROUND_VARIANTS):
            surf.blit(self.tiles[tl.variant], tl.dest)
        surf.blit(self.light, (0, 0), special_flags=pygame.BLEND_RGB_MULT)
        surf.blit(self.overlay, (0, 0))
        return surf

    def draw(self, screen: pygame.Surface, state: GameState) -> None:
        SCENE_DRAW.get(state.screen)(self, screen, state)
        self.touch.draw(screen, state, self.fonts)
        step = state.tutorial_step
        if step is not None:  # arriba de todo: la pausa, la elección y la tienda
            draw_tutorial(screen, state, step, (self.mid_font, self.font))
        if state.debug.active:
            draw_debug(screen, state.debug, self.font)
            if state.debug.panels and state.screen is Screen.PLAYING:
                draw_debug_panels(screen, state, self.font)
