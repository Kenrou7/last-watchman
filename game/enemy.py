"""Enemigos: persecución, contacto y separación. Sin dibujado."""

import math


class Enemy:
    __slots__ = ("x", "y", "speed", "radius", "damage", "hp", "max_hp", "flash", "flash_time",
                 "kind", "xp")

    def __init__(self, x: float, y: float, speed: float, radius: float, damage: int,
                 hp: float = 1, flash_time: float = 0.1, kind: str = "basic", xp: int = 1):
        self.x = x
        self.y = y
        self.speed = speed
        self.radius = radius
        self.damage = damage
        self.hp = hp
        self.max_hp = hp
        self.flash = 0.0  # s restantes del parpadeo de impacto
        self.flash_time = flash_time
        self.kind = kind
        self.xp = xp

    @property
    def alive(self) -> bool:
        return self.hp > 0

    def take_damage(self, amount: float) -> None:
        self.hp = max(0, self.hp - amount)
        self.flash = self.flash_time

    def tick(self, dt: float) -> None:
        if self.flash > 0:
            self.flash = max(0.0, self.flash - dt)

    def chase(self, tx: float, ty: float, dt: float) -> None:
        dx, dy = tx - self.x, ty - self.y
        dist = math.hypot(dx, dy)
        if dist > 1e-6:
            step = min(self.speed * dt, dist)
            self.x += dx / dist * step
            self.y += dy / dist * step

    def touches(self, x: float, y: float, radius: float) -> bool:
        r = self.radius + radius
        dx, dy = self.x - x, self.y - y
        return dx * dx + dy * dy < r * r


def _push_apart(a: Enemy, b: Enemy, strength: float) -> None:
    dx, dy = b.x - a.x, b.y - a.y
    min_d = a.radius + b.radius
    d2 = dx * dx + dy * dy
    if d2 >= min_d * min_d:
        return
    if d2 < 1e-9:  # exactamente encimados: separar en x
        dx, dy, d = 1.0, 0.0, 1.0
    else:
        d = math.sqrt(d2)
    push = (min_d - d) * strength / 2
    nx, ny = dx / d, dy / d
    a.x -= nx * push
    a.y -= ny * push
    b.x += nx * push
    b.y += ny * push


def separate(enemies: list[Enemy], strength: float, big_radius: float = 30) -> None:
    """Empuja enemigos solapados para que no se apilen.

    Usa una grilla espacial: cada enemigo solo se compara con los de su celda y
    las vecinas, así el costo crece ~lineal en vez de O(n²). Los enemigos muy
    grandes (jefe, radio > big_radius) quedan fuera de la grilla, para no
    agrandar las celdas, y se comparan contra todos (O(n) cada uno).
    """
    if len(enemies) < 2:
        return
    big = [e for e in enemies if e.radius > big_radius]
    if big:
        for b in big:
            for e in enemies:
                if e is not b:
                    _push_apart(b, e, strength)
        enemies = [e for e in enemies if e.radius <= big_radius]
        if len(enemies) < 2:
            return
    cell = max(e.radius for e in enemies) * 2
    grid: dict[tuple[int, int], list[Enemy]] = {}
    for e in enemies:
        grid.setdefault((int(e.x // cell), int(e.y // cell)), []).append(e)

    for (cx, cy), bucket in grid.items():
        neighbors = []
        for ox in (-1, 0, 1):
            for oy in (-1, 0, 1):
                other = grid.get((cx + ox, cy + oy))
                if other:
                    neighbors.extend(other)
        for a in bucket:
            for b in neighbors:
                if b is a or id(b) < id(a):  # cada par una sola vez
                    continue
                _push_apart(a, b, strength)
