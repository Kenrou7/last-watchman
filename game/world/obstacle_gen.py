"""Generación por semilla de los obstáculos de una partida.

Coloca formas al azar (game/world/obstacle_defs.py) hasta llegar a la cobertura
sorteada. Cada forma reserva a su alrededor `gap` celdas donde no puede caer
otra, ni el borde del mapa: como los obstáculos nunca se tocan, no pueden
encerrar una zona. Igual se verifica con un BFS y se falla al arrancar si no.
"""

import math
import random

from game.world.obstacle_defs import LAYOUT, ObstacleLayout, ShapeDef
from game.world.obstacles import Obstacle, ObstacleMap, Rect

CellRect = tuple[int, int, int, int]  # cx, cy, w, h en celdas


def _shape_cells(shape: ShapeDef, rng: random.Random) -> list[CellRect]:
    """Rectángulos de la forma en celdas, relativos a (0, 0)."""
    length = rng.randint(*shape.length)
    width = rng.randint(*shape.width)
    horizontal = rng.random() < 0.5
    first = (0, 0, length, width) if horizontal else (0, 0, width, length)
    if not shape.corner:
        return [first]
    arm = rng.randint(*shape.length)
    # El segundo brazo sale de una de las puntas, perpendicular al primero.
    if horizontal:
        x = 0 if rng.random() < 0.5 else length - width
        return [first, (x, width, width, arm - width)] if arm > width else [first]
    y = 0 if rng.random() < 0.5 else length - width
    return [first, (width, y, arm - width, width)] if arm > width else [first]


def _cells_of(rects: list[CellRect]) -> set[tuple[int, int]]:
    return {(x + i, y + j) for x, y, w, h in rects for i in range(w) for j in range(h)}


class _Placer:
    """Lleva las celdas reservadas (obstáculos + su margen) mientras se coloca."""

    def __init__(self, cols: int, rows: int, layout: ObstacleLayout, start: tuple[float, float]):
        self.cols, self.rows, self.layout = cols, rows, layout
        self.reserved: set[tuple[int, int]] = set()
        self.start = start
        self.blocked = 0

    def fits(self, cells: set[tuple[int, int]]) -> bool:
        g, cell = self.layout.gap, self.layout.cell
        sx, sy = self.start
        clear = self.layout.start_clear
        for cx, cy in cells:
            if not (g <= cx < self.cols - g and g <= cy < self.rows - g):
                return False
            if (cx, cy) in self.reserved:
                return False
            # Distancia del inicio a la celda (rectángulo), no a su centro.
            qx = min(max(sx, cx * cell), (cx + 1) * cell)
            qy = min(max(sy, cy * cell), (cy + 1) * cell)
            if math.hypot(sx - qx, sy - qy) < clear:
                return False
        return True

    def place(self, cells: set[tuple[int, int]]) -> None:
        g = self.layout.gap
        for cx, cy in cells:
            for i in range(-g, g + 1):
                for j in range(-g, g + 1):
                    self.reserved.add((cx + i, cy + j))
        self.blocked += len(cells)


def generate(
    map_w: float,
    map_h: float,
    start: tuple[float, float],
    rng: random.Random,
    layout: ObstacleLayout = LAYOUT,
) -> ObstacleMap:
    """Obstáculos de una partida. Misma semilla → mismo mapa."""
    cell = layout.cell
    cols, rows = math.ceil(map_w / cell), math.ceil(map_h / cell)
    target = rng.uniform(*layout.coverage) * cols * rows
    kinds = list(layout.shapes)
    weights = [layout.shapes[k].weight for k in kinds]
    placer = _Placer(cols, rows, layout, start)
    obstacles: list[Obstacle] = []
    for _ in range(layout.max_attempts):
        if placer.blocked >= target:
            break
        kind = rng.choices(kinds, weights)[0]
        rel = _shape_cells(layout.shapes[kind], rng)
        ox, oy = rng.randrange(cols), rng.randrange(rows)
        rects = [(ox + x, oy + y, w, h) for x, y, w, h in rel]
        cells = _cells_of(rects)
        if placer.fits(cells):
            placer.place(cells)
            obstacles.append(Obstacle(kind, tuple(_to_px(r, cell) for r in rects)))
    result = ObstacleMap(obstacles, map_w, map_h, cell)
    _check_connected(result, start)
    return result


def _to_px(r: CellRect, cell: int) -> Rect:
    x, y, w, h = r
    return float(x * cell), float(y * cell), float(w * cell), float(h * cell)


def _check_connected(obstacles: ObstacleMap, start: tuple[float, float]) -> None:
    free = sum(1 for _ in obstacles.free_cells())
    reached = len(obstacles.reachable_from(*obstacles.cell_of(*start)))
    if reached != free:
        raise RuntimeError(f"Mapa con zonas encerradas: {reached} de {free} celdas alcanzables")
