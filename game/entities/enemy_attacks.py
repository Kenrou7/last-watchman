"""Ataques a distancia de los enemigos: distancia preferida, aviso, disparo y proyectiles.

Sin dibujado. Los datos de cada ataque están en game/entities/attack_defs.py. El aviso
(`Enemy.windup > 0`) siempre precede al disparo: un proyectil enemigo solo nace
cuando el aviso llega a 0. Los proyectiles enemigos son `Projectile` (los
mismos que los del jugador) en una lista aparte, con su propio tope.
"""

import math
from collections.abc import Callable, Iterable, Mapping

from game.combat import damage_causes
from game.combat.weapons import LineOfSight, Projectile
from game.entities.attack_defs import RangedAttackDef
from game.entities.enemy import Enemy
from game.entities.enemy_defs import ENEMY_DEFS, EnemyDef
from game.entities.player import Player
from game.world.obstacles import ObstacleMap

Waypoint = Callable[[float, float, float, float], tuple[float, float]]


def move_enemy(  # noqa: PLR0913, PLR0917 - lo que el movimiento lee del estado
    e: Enemy,
    attack: RangedAttackDef,
    target: tuple[float, float],
    waypoint: Waypoint,
    sees: LineOfSight,
    dt: float,
) -> None:
    """Mueve un enemigo con ataque a distancia: se queda a su distancia preferida (o persigue).

    Mientras avisa un disparo no se mueve. Sin línea de vista se acerca (por el
    flow field) aunque ya esté a la distancia preferida, para poder apuntar.
    """
    tx, ty = target
    if attack.preferred_distance == 0:
        e.chase(*waypoint(e.x, e.y, tx, ty), dt)
        return
    if e.windup > 0:
        return
    dist = math.hypot(tx - e.x, ty - e.y)
    if dist > attack.preferred_distance + attack.distance_slack or not sees(e.x, e.y, tx, ty):
        e.chase(*waypoint(e.x, e.y, tx, ty), dt)
    elif dist < attack.preferred_distance - attack.distance_slack:
        e.chase(2 * e.x - tx, 2 * e.y - ty, dt)  # alejarse en línea recta del jugador


def _can_shoot(e: Enemy, attack: RangedAttackDef, player: Player, sees: LineOfSight) -> bool:
    dx, dy = player.x - e.x, player.y - e.y
    if dx * dx + dy * dy > attack.trigger_range * attack.trigger_range:
        return False
    return not attack.needs_sight or sees(e.x, e.y, player.x, player.y)


def _shoot(e: Enemy, attack: RangedAttackDef, player: Player) -> list[Projectile]:
    """Proyectiles del disparo, saliendo del borde del enemigo hacia la posición del jugador."""
    base = math.atan2(player.y - e.y, player.x - e.x)
    angles = [base + 2 * math.pi * k / attack.count for k in range(attack.count)]
    return shots_from(e, angles, attack.speed, attack.damage, attack.radius, attack.max_distance)


def shots_from(  # noqa: PLR0913, PLR0917 - lo que define a un proyectil enemigo
    e: Enemy,
    angles: Iterable[float],
    speed: float,
    damage: float,
    radius: float,
    max_distance: float,
) -> list[Projectile]:
    """Un proyectil por ángulo, saliendo del borde del enemigo (también los usa el jefe)."""
    shots = []
    for angle in angles:
        ux, uy = math.cos(angle), math.sin(angle)
        shots.append(
            Projectile(
                e.x + ux * e.radius,
                e.y + uy * e.radius,
                ux * speed,
                uy * speed,
                damage,
                radius,
                max_distance,
            )
        )
    return shots


def update_attacks(  # noqa: PLR0913, PLR0917 - lo que el ataque lee del estado
    enemies: Iterable[Enemy],
    player: Player,
    sees: LineOfSight,
    projectiles: list[Projectile],
    dt: float,
    cap: int,
    defs: Mapping[str, EnemyDef] = ENEMY_DEFS,
) -> None:
    """Avanza el ciclo espera → aviso → disparo de cada enemigo con ataque a distancia.

    Si al terminar el aviso el jugador ya no está a tiro (o a la vista), el
    disparo se pierde y el ciclo vuelve a empezar. Los proyectiles nuevos se
    agregan a `projectiles` sin pasar de `cap`.
    """
    for e in enemies:
        attack = defs[e.kind].ranged
        if attack is None or e.held:  # aturdido o retrocediendo: el ciclo queda en pausa
            continue
        if e.windup > 0:
            e.windup -= dt
            if e.windup <= 0:
                e.windup = 0.0
                e.attack_cooldown = attack.cooldown
                if _can_shoot(e, attack, player, sees):
                    room = max(0, cap - len(projectiles))
                    projectiles.extend(_shoot(e, attack, player)[:room])
            continue
        e.attack_cooldown = max(0.0, e.attack_cooldown - dt)
        if e.attack_cooldown == 0 and _can_shoot(e, attack, player, sees):
            e.windup = attack.windup


def update_enemy_projectiles(
    projectiles: Iterable[Projectile], player: Player, obstacles: ObstacleMap, dt: float
) -> list[Projectile]:
    """Mueve los proyectiles enemigos; los frenan los muros y el jugador.

    Un proyectil que toca al jugador se consume aunque esté invulnerable (no le
    hace daño): así una ráfaga no pega dos veces en la misma ventana. Devuelve
    los que siguen vivos.
    """
    alive = []
    for proj in projectiles:
        proj.update(dt)
        if obstacles.point_blocked(proj.x, proj.y):
            proj.alive = False
        elif _touches(proj, player):
            proj.alive = False
            player.take_damage(round(proj.damage), damage_causes.PROJECTILE)
        if proj.alive:
            alive.append(proj)
    return alive


def _touches(proj: Projectile, player: Player) -> bool:
    r = proj.radius + player.radius
    dx, dy = proj.x - player.x, proj.y - player.y
    return dx * dx + dy * dy < r * r
