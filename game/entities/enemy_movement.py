"""Movimiento de los enemigos: persecución, rodeo, intercepción y embestida. Sin dibujado.

Cada comportamiento es una función en `BEHAVIORS`, elegida por
`EnemyDef.movement.behavior` (datos en game/entities/movement_defs.py). Los enemigos con
ataque a distancia se mueven según su ataque (game/entities/enemy_attacks.py). Todos
caminan hacia su objetivo a través de `waypoint` (flow field): con vista al
jugador van derecho al objetivo; sin vista, rodean los muros.
"""

import math
from collections.abc import Callable, Iterable, Mapping
from dataclasses import dataclass
from typing import Any

from game.combat.weapons import LineOfSight
from game.core.validation import require_known
from game.entities.enemy import Enemy
from game.entities.enemy_attacks import Waypoint, move_enemy
from game.entities.enemy_defs import ENEMY_DEFS, EnemyDef
from game.entities.movement_defs import ChargeDef, InterceptDef, SurroundDef
from game.world.obstacles import ObstacleMap

Vec = tuple[float, float]

# Ángulo áureo: ángulos sucesivos k·φ quedan siempre bien repartidos en el círculo.
GOLDEN_ANGLE = math.pi * (3 - math.sqrt(5))


@dataclass(frozen=True)
class MoveContext:
    """Lo que el movimiento lee del estado en un frame."""

    player: Vec
    velocity: Vec  # px/s del jugador en el último frame
    waypoint: Waypoint
    sees: LineOfSight
    obstacles: ObstacleMap


def approach_direction(index: int) -> Vec:
    """Dirección de rodeo del enemigo número `index` de la partida (unitaria)."""
    angle = index * GOLDEN_ANGLE
    return math.cos(angle), math.sin(angle)


def surround_target(e: Enemy, d: SurroundDef, player: Vec) -> Vec:
    """Punto alrededor del jugador en la dirección propia del enemigo; converge al acercarse."""
    px, py = player
    dist = math.hypot(px - e.x, py - e.y)
    offset = min(d.radius, d.ratio * dist)
    return px + e.approach_x * offset, py + e.approach_y * offset


def intercept_target(e: Enemy, d: InterceptDef, player: Vec, velocity: Vec) -> Vec:
    """Posición predicha del jugador. El adelanto no pasa de `max_lead` ni de la distancia."""
    px, py = player
    lx, ly = velocity[0] * d.lead_time, velocity[1] * d.lead_time
    lead = math.hypot(lx, ly)
    cap = min(d.max_lead, math.hypot(px - e.x, py - e.y))
    if lead > cap:
        lx, ly = lx * cap / lead, ly * cap / lead
    return px + lx, py + ly


# Corren para cada enemigo en cada frame: sin capas de más (cuenta en el navegador).


def _chase(e: Enemy, d: object, ctx: MoveContext, dt: float) -> None:
    e.chase(*ctx.waypoint(e.x, e.y, *ctx.player), dt)


def _surround(e: Enemy, d: SurroundDef, ctx: MoveContext, dt: float) -> None:
    tx, ty = _inside_map(surround_target(e, d, ctx.player), e.radius, ctx.obstacles)
    e.chase(*ctx.waypoint(e.x, e.y, tx, ty), dt)


def _intercept(e: Enemy, d: InterceptDef, ctx: MoveContext, dt: float) -> None:
    target = intercept_target(e, d, ctx.player, ctx.velocity)
    tx, ty = _inside_map(target, e.radius, ctx.obstacles)
    e.chase(*ctx.waypoint(e.x, e.y, tx, ty), dt)


def _inside_map(point: Vec, r: float, obstacles: ObstacleMap) -> Vec:
    """El objetivo corrido adentro del mapa: con el jugador contra un borde, no salir del mapa."""
    x, y = point
    return min(max(x, r), obstacles.map_w - r), min(max(y, r), obstacles.map_h - r)


def _charge(e: Enemy, d: ChargeDef, ctx: MoveContext, dt: float) -> None:
    """Ciclo acercarse → aviso (quieto) → embestida → aturdido (ver hold_by_status)."""
    if e.charge_left > 0:
        if dash(e, d.speed, ctx.obstacles, dt):
            e.stun = d.stun
            e.attack_cooldown = d.cooldown
        return
    if e.windup > 0:
        e.windup -= dt
        if e.windup <= 0:
            e.windup = 0.0
            _aim_dash(e, d, ctx.player)
        return
    e.attack_cooldown = max(0.0, e.attack_cooldown - dt)
    px, py = ctx.player
    in_range = math.hypot(px - e.x, py - e.y) <= d.trigger_range
    if e.attack_cooldown == 0 and in_range and ctx.sees(e.x, e.y, px, py):
        e.windup = d.windup
        return
    _surround(e, d.approach, ctx, dt)


def _aim_dash(e: Enemy, d: ChargeDef, player: Vec) -> None:
    """Fija la dirección hacia donde está el jugador al terminar el aviso."""
    dx, dy = player[0] - e.x, player[1] - e.y
    dist = math.hypot(dx, dy)
    e.charge_x, e.charge_y = (dx / dist, dy / dist) if dist > 1e-6 else (1.0, 0.0)
    e.charge_left = d.distance


def dash(e: Enemy, speed: float, obstacles: ObstacleMap, dt: float) -> bool:
    """Avanza la embestida en curso en pasos de medio radio; un muro o el borde la cortan.

    Devuelve True si la embestida terminó en este frame (también la usa el jefe).
    """
    total = min(speed * dt, e.charge_left)
    moved, blocked = slide(e, e.charge_x, e.charge_y, total, obstacles)
    e.charge_left = 0.0 if blocked else e.charge_left - moved
    if e.charge_left <= 1e-6:
        e.charge_left = 0.0
        return True
    return False


def slide(
    e: Enemy, ux: float, uy: float, distance: float, obstacles: ObstacleMap
) -> tuple[float, bool]:
    """Avanza `distance` px en la dirección unitaria (ux, uy), en pasos de medio radio.

    Un muro o el borde lo frenan. Devuelve (px recorridos, si chocó).
    """
    steps = max(1, math.ceil(distance / (e.radius / 2)))
    step = distance / steps
    for k in range(steps):
        nx, ny = e.x + ux * step, e.y + uy * step
        if _hits_wall(nx, ny, e.radius, obstacles):
            return k * step, True
        e.x, e.y = nx, ny
    return distance, False


def hold_by_status(e: Enemy, obstacles: ObstacleMap, dt: float) -> bool:
    """Avanza retroceso y aturdimiento. True si el enemigo no se mueve por su cuenta este frame."""
    if not e.held:
        return False
    if e.knock_left > 0:
        t = min(dt, e.knock_left)
        speed = math.hypot(e.knock_x, e.knock_y)
        if speed > 0:
            slide(e, e.knock_x / speed, e.knock_y / speed, speed * t, obstacles)
        e.knock_left = max(0.0, e.knock_left - dt)
    if e.stun > 0:
        e.stun = max(0.0, e.stun - dt)
    return True


def _hits_wall(x: float, y: float, r: float, obstacles: ObstacleMap) -> bool:
    out = x < r or y < r or x > obstacles.map_w - r or y > obstacles.map_h - r
    return out or obstacles.overlaps(x, y, r)


Behavior = Callable[[Enemy, Any, MoveContext, float], None]

BEHAVIORS: dict[str, Behavior] = {
    "chase": _chase,
    "surround": _surround,
    "intercept": _intercept,
    "charge": _charge,
}


def validate_behaviors(defs: Mapping[str, EnemyDef]) -> None:
    """Cada enemigo usa un comportamiento que existe en BEHAVIORS."""
    for kind, d in defs.items():
        require_known(f"enemigo {kind!r}", "movement", d.movement.behavior, BEHAVIORS)


validate_behaviors(ENEMY_DEFS)  # al importar: falla al arrancar, no a mitad de partida


def move_enemies(
    enemies: Iterable[Enemy],
    ctx: MoveContext,
    dt: float,
    defs: Mapping[str, EnemyDef] = ENEMY_DEFS,
) -> None:
    """Mueve a cada enemigo según su estado, su ataque a distancia o su comportamiento."""
    plan = {kind: (BEHAVIORS[d.movement.behavior], d.movement) for kind, d in defs.items()}
    for e in enemies:
        if hold_by_status(e, ctx.obstacles, dt):
            continue
        # Ralentizado: el comportamiento corre en cámara lenta (su avance y sus tiempos).
        step_dt = dt * e.slow_factor if e.slow_left > 0 else dt
        attack = defs[e.kind].ranged
        if attack is None:
            behavior, movement = plan[e.kind]
            behavior(e, movement, ctx, step_dt)
        else:
            move_enemy(e, attack, ctx.player, ctx.waypoint, ctx.sees, step_dt)
