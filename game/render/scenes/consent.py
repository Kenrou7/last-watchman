"""Pantalla del permiso de métricas sobre el fondo fijo."""

import pygame

from game.core.state import GameState
from game.render.consent import draw_consent
from game.render.frame import Renderer
from game.render.registries import SCENE_DRAW
from game.telemetry.consent_view import ConsentScreen


def draw_consent_screen(r: Renderer, screen: pygame.Surface, state: GameState) -> None:
    screen.blit(r.backdrop, (0, 0))
    draw_consent(screen, state, r.fonts)


SCENE_DRAW.register(ConsentScreen.ASK, draw_consent_screen)
