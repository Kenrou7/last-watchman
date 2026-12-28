"""Enemigos: persecución, contacto y separación. Sin dibujado.

Los comportamientos de movimiento (rodeo, intercepción, embestida) están en
game/entities/enemy_movement.py.
"""

import math


class Enemy:
    __slots__ = (
        "x",
        "y",
        "speed",
        "radius",
        "damage",
        "hp",
        "max_hp",
        "flash",
        "flash_time",
        "kind",
        "xp",
        "attack_cooldown",
        "windup",
        "approach_x",
        "approach_y",
        "charge_x",
        "charge_y",
        "charge_left",
        "stun",
        "knock_x",
        "knock_y",
        "knock_left",
        "slow_left",
        "slow_factor",
        "affixes",
        "damage_taken",
        "since_hit",
    )

    def __init__(  # noqa: PLR0913, PLR0917 - stats completas del enemigo; las arma spawner.py
        self,
        x: float,
        y: float,
        speed: float,
        radius: float,
        damage: int,
        hp: float = 1,
        flash_time: float = 0.1,
        kind: str = "basic",
        xp: int = 1,
    ) -> None:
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
        # Ataque a distancia (game/entities/enemy_attacks.py): s hasta poder avisar y s de
        # aviso restantes. También los usa la embestida (game/entities/enemy_movement.py):
        # el aviso se dibuja igual.
        self.attack_cooldown = 0.0
        self.windup = 0.0
        # Rodeo: dirección (unitaria) del punto alrededor del jugador al que se acerca.
        self.approach_x = 1.0
        self.approach_y = 0.0
        # Embestida: dirección y px que le quedan por recorrer.
        self.charge_x = 0.0
        self.charge_y = 0.0
        self.charge_left = 0.0
        # Estados (game/entities/enemy_movement.py → hold_by_status): s de aturdimiento
        # (no se mueve ni ataca) y retroceso (px/s y s que le quedan). Los usan la embestida
        # y las habilidades.
        self.stun = 0.0
        self.knock_x = 0.0
        self.knock_y = 0.0
        self.knock_left = 0.0
        # Ralentización (bengala): s que quedan y fracción de velocidad que conserva.
        # game/entities/enemy_movement.py la aplica al tiempo del frame.
        self.slow_left = 0.0
        self.slow_factor = 1.0
        # Élite (game/entities/elites.py): ids de sus afijos, fracción del daño que recibe
        # (Blindado) y s desde el último daño (Regenerante).
        self.affixes: tuple[str, ...] = ()
        self.damage_taken = 1.0
        self.since_hit = 0.0

    @property
    def alive(self) -> bool:
        return self.hp > 0

    @property
    def held(self) -> bool:
        """Aturdido o retrocediendo: no se mueve por su cuenta ni ataca."""
        return self.stun > 0 or self.knock_left > 0

    def stun_for(self, seconds: float) -> None:
        """Aturde `seconds` s (no acorta un aturdimiento más largo en curso)."""
        self.stun = max(self.stun, seconds)

    def knock_back(self, vx: float, vy: float, seconds: float) -> None:
        """Retrocede a (vx, vy) px/s durante `seconds` s."""
        self.knock_x, self.knock_y, self.knock_left = vx, vy, seconds

    def slow_for(self, seconds: float, factor: float) -> None:
        """Ralentiza `seconds` s a `factor` de la velocidad (0.5 = la mitad).

        Nunca debilita una ralentización en curso: se queda el factor más bajo y el
        tiempo más largo de las dos.
        """
        if self.slow_left > 0:
            factor = min(factor, self.slow_factor)
            seconds = max(seconds, self.slow_left)
        self.slow_factor, self.slow_left = factor, seconds

    def take_damage(self, amount: float) -> None:
        self.hp = max(0, self.hp - amount * self.damage_taken)
        self.flash = self.flash_time
        self.since_hit = 0.0

    def tick(self, dt: float) -> None:
        self.since_hit += dt
        if self.slow_left > 0:
            self.slow_left = max(0.0, self.slow_left - dt)
            if self.slow_left == 0:
                self.slow_factor = 1.0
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
    for b in (e for e in enemies if e.radius > big_radius):
        _push_from_all(b, enemies, strength)
    small = [e for e in enemies if e.radius <= big_radius]
    if len(small) < 2:
        return
    grid = _build_grid(small, max(e.radius for e in small) * 2)
    for (cx, cy), bucket in grid.items():
        neighbors = _neighbors(grid, cx, cy)
        for i in bucket:
            a = small[i]
            for j in neighbors:
                # Cada par una sola vez y siempre en el mismo orden (por índice, no por
                # id(): con id() el orden cambia entre corridas y la partida no se repite).
                if j > i:
                    _push_apart(a, small[j], strength)


def _push_from_all(b: Enemy, enemies: list[Enemy], strength: float) -> None:
    for e in enemies:
        if e is not b:
            _push_apart(b, e, strength)


Grid = dict[tuple[int, int], list[int]]  # celda → índices en la lista de enemigos


def _build_grid(enemies: list[Enemy], cell: float) -> Grid:
    grid: Grid = {}
    for i, e in enumerate(enemies):
        grid.setdefault((int(e.x // cell), int(e.y // cell)), []).append(i)
    return grid


def _neighbors(grid: Grid, cx: int, cy: int) -> list[int]:
    """Índices de los enemigos de la celda (cx, cy) y de sus 8 vecinas."""
    found: list[int] = []
    for ox in (-1, 0, 1):
        for oy in (-1, 0, 1):
            found.extend(grid.get((cx + ox, cy + oy), ()))
    return found
