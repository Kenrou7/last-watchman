"""Qué hace cada pantalla con el teclado, el mouse y los toques, por registro.

Cada módulo de game/ui/scenes/ registra el manejador de su pantalla. Sumar una
pantalla es agregar un archivo ahí (y su dibujado en game/render/scenes/).
"""

from collections.abc import Callable
from enum import Enum
from typing import TYPE_CHECKING

import pygame

from game.core.registry import Registry

if TYPE_CHECKING:
    from game.core.state import GameState

SceneInput = Callable[["GameState", pygame.event.Event], None]

SCENE_INPUT: Registry[Enum, SceneInput] = Registry("pantalla (entrada)", "game.ui.scenes")
