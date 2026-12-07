"""Mapa de obstáculos: grilla gruesa, índice espacial y colisión círculo-rectángulo.

Los obstáculos son rectángulos alineados a la grilla (celdas de `cell` px), así
que cada celda está bloqueada o libre. El índice guarda, por celda, qué
rectángulos la ocupan: una consulta mira solo las celdas que toca el círculo y
no recorre todos los muros. Sin dibujado. La generación vive en
game/world/obstacle_gen.py.
"""

import math
from collections import deque
from collections.abc import Iterable, Iterator, Sequence
from dataclasses import dataclass
from typing import Protocol

Rect = tuple[float, float, float, float]  # x, y, w, h en px


class Body(Protocol):
    """Algo redondo con posición (jugador, enemigo, gema, moneda)."""

    x: float
    y: float
    radius: float


PUSH_PASSES = 3  # una corrección por pasada: alcanza para los rincones entre dos rectángulos


@dataclass(frozen=True)
class Obstacle:
    """Un obstáculo: uno o más rectángulos (dos para un muro en L)."""

    kind: str
    rects: tuple[Rect, ...]

    @property
    def bounds(self) -> Rect:
        x0 = min(r[0] for r in self.rects)
        y0 = min(r[1] for r in self.rects)
        x1 = max(r[0] + r[2] for r in self.rects)
        y1 = max(r[1] + r[3] for r in self.rects)
        return x0, y0, x1 - x0, y1 - y0


class ObstacleMap:
    def __init__(
        self, obstacles: Sequence[Obstacle], map_w: float, map_h: float, cell: int
    ) -> None:
        self.obstacles = tuple(obstacles)
        self.map_w, self.map_h, self.cell = map_w, map_h, cell
        self.cols = math.ceil(map_w / cell)
        self.rows = math.ceil(map_h / cell)
        self.rects: list[Rect] = []
        self.rect_owner: list[int] = []  # índice del obstáculo de cada rectángulo
        self._cells: list[list[int]] = [[] for _ in range(self.cols * self.rows)]
        for oi, ob in enumerate(self.obstacles):
            for rect in ob.rects:
                self._add_rect(rect, oi)
        self.blocked = bytearray(1 if ids else 0 for ids in self._cells)

    def _add_rect(self, rect: Rect, owner: int) -> None:
        ri = len(self.rects)
        self.rects.append(rect)
        self.rect_owner.append(owner)
        x, y, w, h = rect
        for cy in range(int(y // self.cell), math.ceil((y + h) / self.cell)):
            for cx in range(int(x // self.cell), math.ceil((x + w) / self.cell)):
                self._cells[cy * self.cols + cx].append(ri)

    # --- Celdas ----------------------------------------------------------------

    def cell_of(self, x: float, y: float) -> tuple[int, int]:
        c = self.cell
        return (
            min(max(int(x // c), 0), self.cols - 1),
            min(max(int(y // c), 0), self.rows - 1),
        )

    def cell_center(self, cx: int, cy: int) -> tuple[float, float]:
        return (cx + 0.5) * self.cell, (cy + 0.5) * self.cell

    def is_free(self, cx: int, cy: int) -> bool:
        """La celda está dentro del mapa y sin obstáculo."""
        return 0 <= cx < self.cols and 0 <= cy < self.rows and not self.blocked[cy * self.cols + cx]

    def point_blocked(self, x: float, y: float) -> bool:
        return not self.is_free(int(x // self.cell), int(y // self.cell))

    @property
    def coverage(self) -> float:
        """Fracción de celdas bloqueadas."""
        return sum(self.blocked) / len(self.blocked)

    def free_cells(self) -> Iterator[tuple[int, int]]:
        for i, b in enumerate(self.blocked):
            if not b:
                yield i % self.cols, i // self.cols

    def reachable_from(self, cx: int, cy: int) -> set[tuple[int, int]]:
        """Celdas libres alcanzables desde (cx, cy) moviéndose en 4 direcciones."""
        seen = {(cx, cy)}
        queue = deque(seen)
        while queue:
            x, y = queue.popleft()
            for nx, ny in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
                if (nx, ny) not in seen and self.is_free(nx, ny):
                    seen.add((nx, ny))
                    queue.append((nx, ny))
        return seen

    # --- Consultas espaciales --------------------------------------------------

    def rects_near(self, x0: float, y0: float, x1: float, y1: float) -> set[int]:
        """Índices de los rectángulos que ocupan alguna celda del área [x0, x1] × [y0, y1]."""
        c, cols = self.cell, self.cols
        found: set[int] = set()
        for cy in range(max(int(y0 // c), 0), min(int(y1 // c), self.rows - 1) + 1):
            row = cy * cols
            for cx in range(max(int(x0 // c), 0), min(int(x1 // c), cols - 1) + 1):
                found.update(self._cells[row + cx])
        return found

    def _any_blocked(self, x0: float, y0: float, x1: float, y1: float) -> bool:
        c, cols, blocked = self.cell, self.cols, self.blocked
        for cy in range(max(int(y0 // c), 0), min(int(y1 // c), self.rows - 1) + 1):
            row = cy * cols
            for cx in range(max(int(x0 // c), 0), min(int(x1 // c), cols - 1) + 1):
                if blocked[row + cx]:
                    return True
        return False

    def visible(self, x: float, y: float, w: float, h: float) -> list[Obstacle]:
        """Obstáculos que tocan el rectángulo de vista (coordenadas del mundo)."""
        owners = {self.rect_owner[ri] for ri in self.rects_near(x, y, x + w, y + h)}
        return [self.obstacles[oi] for oi in sorted(owners)]

    def overlaps(self, x: float, y: float, r: float) -> bool:
        """El círculo se mete en algún obstáculo."""
        for ri in self.rects_near(x - r, y - r, x + r, y + r):
            if _penetration(self.rects[ri], x, y, r) is not None:
                return True
        return False

    def push_out(self, x: float, y: float, r: float) -> tuple[float, float]:
        """Posición más cercana de un círculo que no se mete en los rectángulos cercanos.

        Corrige solo la componente que entra en la pared: el resto del
        movimiento se conserva, así que contra un muro se desliza.
        """
        if not self._any_blocked(x - r, y - r, x + r, y + r):
            return x, y  # camino rápido: la mayoría de los cuerpos están en campo abierto
        for _ in range(PUSH_PASSES):
            # Primero la penetración más profunda: si no, la esquina de un rectángulo
            # vecino empuja en diagonal y el cuerpo se traba en la unión entre los dos.
            best, best_d2 = None, 0.0
            for ri in self.rects_near(x - r, y - r, x + r, y + r):
                push = _penetration(self.rects[ri], x, y, r)
                if push is not None and push[0] ** 2 + push[1] ** 2 > best_d2:
                    best, best_d2 = push, push[0] ** 2 + push[1] ** 2
            if best is None:
                break
            x, y = x + best[0], y + best[1]
        return x, y

    def free_spot(self, x: float, y: float, r: float) -> tuple[float, float]:
        """El lugar libre más cercano para un círculo en (x, y) (el mismo si ya está libre)."""
        if not self.overlaps(x, y, r):
            return x, y
        px, py = self.push_out(x, y, r)
        if not self.overlaps(px, py, r) and not self.point_blocked(px, py):
            return px, py
        return self._nearest_free_center(x, y, r)

    def push_bodies(self, bodies: Iterable[Body]) -> None:
        """Saca de los muros a los cuerpos que se metieron (con deslizamiento)."""
        for b in bodies:
            b.x, b.y = self.push_out(b.x, b.y, b.radius)

    def settle(self, bodies: Iterable[Body]) -> None:
        """Corre al lugar libre más cercano los cuerpos que se meten en un muro (botín, spawns)."""
        for b in bodies:
            b.x, b.y = self.free_spot(b.x, b.y, b.radius)

    def settle_buried(self, bodies: Iterable[Body]) -> None:
        """Como `settle`, pero solo mira si el centro cayó en un muro: barato para cada frame."""
        for b in bodies:
            if self.point_blocked(b.x, b.y):
                b.x, b.y = self.free_spot(b.x, b.y, b.radius)

    def _nearest_free_center(self, x: float, y: float, r: float) -> tuple[float, float]:
        start = self.cell_of(x, y)
        seen = {start}
        queue = deque([start])
        while queue:
            cx, cy = queue.popleft()
            if self.is_free(cx, cy):
                center = self.cell_center(cx, cy)
                if not self.overlaps(*center, r):
                    return center
            for n in ((cx + 1, cy), (cx - 1, cy), (cx, cy + 1), (cx, cy - 1)):
                if n not in seen and 0 <= n[0] < self.cols and 0 <= n[1] < self.rows:
                    seen.add(n)
                    queue.append(n)
        raise RuntimeError(f"No hay lugar libre para un radio {r} en el mapa")


def _penetration(rect: Rect, x: float, y: float, r: float) -> tuple[float, float] | None:
    """Vector mínimo que saca al círculo del rectángulo, o None si no se tocan."""
    rx, ry, rw, rh = rect
    qx = min(max(x, rx), rx + rw)
    qy = min(max(y, ry), ry + rh)
    dx, dy = x - qx, y - qy
    d2 = dx * dx + dy * dy
    if d2 >= r * r:
        return None
    if d2 > 1e-12:
        d = math.sqrt(d2)
        k = (r - d) / d
        return dx * k, dy * k
    # El centro quedó adentro: salir por la cara más cercana.
    exits = (
        (x - rx + r, (-1.0, 0.0)),
        (rx + rw - x + r, (1.0, 0.0)),
        (y - ry + r, (0.0, -1.0)),
        (ry + rh - y + r, (0.0, 1.0)),
    )
    dist, (ux, uy) = min(exits, key=lambda e: e[0])
    return ux * dist, uy * dist


EMPTY_MAP_CELL = 40


def empty_map(map_w: float, map_h: float, cell: int = EMPTY_MAP_CELL) -> ObstacleMap:
    """Mapa sin obstáculos (tests de otros sistemas y campo abierto)."""
    return ObstacleMap((), map_w, map_h, cell)
