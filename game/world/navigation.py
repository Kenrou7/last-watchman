"""Navegación de enemigos alrededor de los obstáculos: flow field sobre la grilla gruesa.

Un BFS desde la celda del jugador da la distancia (en pasos) de cada celda libre
cercana. Un enemigo va hacia la celda vecina más cerca del jugador; si su celda
ve al jugador en línea recta, va derecho. El campo se recalcula solo cuando el
jugador cambia de celda, y como mucho cada `min_interval` segundos, para no
hacer un BFS por frame (parámetros en game/world/obstacle_defs.py → NAV).
"""

import math
from collections import deque

from game.world.obstacle_defs import NAV, NavDef
from game.world.obstacles import ObstacleMap

# Orden de vecinos: las diagonales se prueban primero; a igual distancia gana la diagonal,
# que acorta camino. Solo se usan si las dos celdas ortogonales también están libres.
_NEIGHBORS = ((1, 1), (1, -1), (-1, 1), (-1, -1), (1, 0), (-1, 0), (0, 1), (0, -1))


class FlowField:
    def __init__(self, obstacles: ObstacleMap, nav: NavDef = NAV) -> None:
        self.obstacles = obstacles
        self.nav = nav
        self.dist = [-1] * (obstacles.cols * obstacles.rows)
        self._touched: list[int] = []
        self.sees_player: set[int] = set()
        self.player_cell: tuple[int, int] | None = None
        self._since = math.inf
        self.recomputes = 0

    def update(self, px: float, py: float, dt: float) -> None:
        """Recalcula si el jugador cambió de celda y pasó `min_interval` desde el último."""
        self._since += dt
        cell = self.obstacles.cell_of(px, py)
        if cell != self.player_cell and self._since >= self.nav.min_interval:
            self._recompute(cell, px, py)

    def _recompute(self, cell: tuple[int, int], px: float, py: float) -> None:
        ob, dist = self.obstacles, self.dist
        cols = ob.cols
        for i in self._touched:
            dist[i] = -1
        touched = self._touched = []
        self.player_cell, self._since = cell, 0.0
        self.recomputes += 1
        sx, sy = cell
        r = self.nav.radius
        start = sy * cols + sx
        dist[start] = 0
        touched.append(start)
        queue = deque([(sx, sy)])
        while queue:
            x, y = queue.popleft()
            d = dist[y * cols + x] + 1
            for nx, ny in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
                if abs(nx - sx) > r or abs(ny - sy) > r or not ob.is_free(nx, ny):
                    continue
                i = ny * cols + nx
                if dist[i] < 0:
                    dist[i] = d
                    touched.append(i)
                    queue.append((nx, ny))
        self._compute_sight(px, py)

    def _compute_sight(self, px: float, py: float) -> None:
        ob, lr = self.obstacles, self.nav.los_radius
        assert self.player_cell is not None
        sx, sy = self.player_cell
        sees = set()
        for i in self._touched:
            cx, cy = i % ob.cols, i // ob.cols
            near = abs(cx - sx) <= lr and abs(cy - sy) <= lr
            if near and clear_line(ob, *ob.cell_center(cx, cy), px, py):
                sees.add(i)
        self.sees_player = sees

    def waypoint(self, x: float, y: float, px: float, py: float) -> tuple[float, float]:
        """Punto hacia el que tiene que caminar un enemigo en (x, y) para llegar al jugador."""
        ob = self.obstacles
        cx, cy = ob.cell_of(x, y)
        cols = ob.cols
        i = cy * cols + cx
        d = self.dist[i]
        if d <= 0 or i in self.sees_player:
            return px, py  # fuera del campo, en la celda del jugador o con vista directa
        dist, rows = self.dist, ob.rows

        def reached(nx: int, ny: int) -> bool:  # alcanzada por el BFS implica libre
            return 0 <= nx < cols and 0 <= ny < rows and dist[ny * cols + nx] >= 0

        best, best_d = None, d
        for ox, oy in _NEIGHBORS:
            nx, ny = cx + ox, cy + oy
            if not reached(nx, ny):
                continue
            if ox and oy and not (reached(cx + ox, cy) and reached(cx, cy + oy)):
                continue  # no cortar esquinas en diagonal
            nd = dist[ny * cols + nx]
            if nd < best_d:
                best, best_d = (nx, ny), nd
        if best is None:
            return px, py
        return ob.cell_center(*best)


def clear_line(ob: ObstacleMap, x0: float, y0: float, x1: float, y1: float) -> bool:
    """No hay celdas bloqueadas en el segmento (muestreado cada media celda)."""
    steps = max(1, math.ceil(math.hypot(x1 - x0, y1 - y0) / (ob.cell / 2)))
    for k in range(1, steps):
        t = k / steps
        if ob.point_blocked(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t):
            return False
    return True
