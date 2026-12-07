"""Registros del dibujado: pantallas, capas de la partida y carteles encima.

- `SCENE_DRAW`: cómo se dibuja cada pantalla (módulos de game/render/scenes/).
- `PLAY_LAYERS`: capas de la partida, de abajo hacia arriba por `order`
  (módulos de game/render/layers/). Se dibujan todas.
- `PLAY_OVERLAYS`: carteles sobre la partida (pausa, elección, Game over…), por
  prioridad: se dibuja solo el primero activo.

Sumar una pantalla, una capa o un cartel es agregar un archivo a esos paquetes.
"""

from collections.abc import Callable
from dataclasses import dataclass
from enum import Enum
from typing import TYPE_CHECKING

import pygame

from game.core.registry import Registry

if TYPE_CHECKING:
    from game.core.state import GameState
    from game.render.frame import Renderer

Draw = Callable[["Renderer", pygame.Surface, "GameState"], None]


@dataclass(frozen=True)
class Layer:
    order: int  # más alto, más arriba
    draw: Draw


@dataclass(frozen=True)
class Overlay:
    order: int  # más bajo, más prioridad
    active: Callable[["GameState"], bool]
    draw: Draw


SCENE_DRAW: Registry[Enum, Draw] = Registry("pantalla (dibujado)", "game.render.scenes")
PLAY_LAYERS: Registry[str, Layer] = Registry("capa de la partida", "game.render.layers")
PLAY_OVERLAYS: Registry[str, Overlay] = Registry("cartel de la partida", "game.render.layers")


def draw_play(r: "Renderer", screen: pygame.Surface, state: "GameState") -> None:
    """La partida: todas las capas en orden y, encima, el primer cartel activo."""
    for layer in sorted(PLAY_LAYERS.values(), key=lambda la: la.order):
        layer.draw(r, screen, state)
    for overlay in sorted(PLAY_OVERLAYS.values(), key=lambda o: o.order):
        if overlay.active(state):
            overlay.draw(r, screen, state)
            return
