"""Aparición de enemigos fuera de la vista, cerca del borde."""

import random

from game import config
from game.enemy import Enemy
from game.enemy_defs import ENEMY_DEFS
from game.waves import EnemyScaling

NO_SCALING = EnemyScaling()


class Spawner:
    def __init__(self, interval: float):
        if interval <= 0:
            raise ValueError(f"interval debe ser > 0: {interval}")
        self.interval = interval
        self.timer = 0.0

    def due(self, dt: float) -> int:
        """Avanza el timer y devuelve cuántos spawns tocan en este frame."""
        self.timer += dt
        count = int(self.timer // self.interval)
        self.timer -= count * self.interval
        return count


def spawn_position(
    view: tuple[float, float, float, float],
    margin: float,
    radius: float,
    map_w: float,
    map_h: float,
    rng: random.Random,
) -> tuple[float, float]:
    """Punto en la banda de `margin` px alrededor de la vista, fuera de ella y dentro del mapa.

    view = (x, y, w, h) en coordenadas del mundo. Si un lado de la banda cae
    fuera del mapa (jugador contra un borde) se usa otro lado.
    """
    vx, vy, vw, vh = view
    d = radius + margin / 2  # centro del enemigo a mitad de la banda, totalmente fuera de vista
    sides = []
    if vx - d >= radius:
        sides.append("left")
    if vx + vw + d <= map_w - radius:
        sides.append("right")
    if vy - d >= radius:
        sides.append("top")
    if vy + vh + d <= map_h - radius:
        sides.append("bottom")
    if not sides:
        raise RuntimeError("El mapa es demasiado chico para spawnear fuera de la vista")

    side = rng.choice(sides)
    if side in ("left", "right"):
        x = vx - d if side == "left" else vx + vw + d
        y = rng.uniform(max(radius, vy - d), min(map_h - radius, vy + vh + d))
    else:
        y = vy - d if side == "top" else vy + vh + d
        x = rng.uniform(max(radius, vx - d), min(map_w - radius, vx + vw + d))
    return x, y


def build_enemy(kind: str, x: float, y: float, scaling: EnemyScaling = NO_SCALING) -> Enemy:
    """Enemigo de tipo `kind` en (x, y), escalado según el nivel de juego (el jefe no escala)."""
    d = ENEMY_DEFS[kind]
    s = NO_SCALING if d.is_boss else scaling
    enemy = Enemy(
        x,
        y,
        s.speed(d.speed),
        d.radius,
        s.damage(d.damage),
        hp=d.hp * s.hp_mult,
        flash_time=config.HIT_FLASH_TIME,
        kind=kind,
        xp=d.xp,
    )
    if d.ranged is not None:
        enemy.attack_cooldown = d.ranged.cooldown
    return enemy
