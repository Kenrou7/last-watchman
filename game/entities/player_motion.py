"""Movimiento del jugador contra los muros, a cualquier velocidad. Sin dibujado."""

import math

from game.entities.player import Player
from game.world.obstacles import ObstacleMap

# Fracción del radio que avanza cada subpaso. Con un paso de a lo sumo un radio,
# el centro nunca pasa la mitad de un muro (los más finos miden una celda, más
# que el diámetro del jugador), así que el empuje siempre lo saca del lado de donde venía.
MAX_STEP_RADII = 1.0


def walk(player: Player, direction: tuple[float, float], dt: float, obstacles: ObstacleMap) -> None:
    """Mueve al jugador `dt` segundos sin atravesar muros ni salir del mapa.

    Con la Agilidad de la tienda sin tope, un frame lento puede pedir un paso más
    largo que el grosor de un muro: se divide en subpasos y se empuja en cada uno.
    """
    max_step = player.radius * MAX_STEP_RADII
    steps = max(1, math.ceil(player.speed * dt / max_step))
    sub_dt = dt / steps
    for _ in range(steps):
        player.move(direction, sub_dt, obstacles.map_w, obstacles.map_h)
        player.x, player.y = obstacles.push_out(player.x, player.y, player.radius)
