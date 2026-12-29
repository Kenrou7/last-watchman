"""Combate: disparos, impactos, muertes y daño por contacto. Sin dibujado."""

from collections.abc import Iterable
from functools import partial

from game.combat import combat_config, damage_causes
from game.combat.weapons import Projectile, Weapon, resolve_hits
from game.entities.enemy import Enemy
from game.entities.player import Player
from game.progression.upgrades import Modifiers
from game.world.navigation import clear_line
from game.world.obstacles import ObstacleMap


def update_projectiles(  # noqa: PLR0913, PLR0917 - lo que el combate lee del estado
    weapons: Iterable[Weapon],
    player: Player,
    enemies: list[Enemy],
    mods: Modifiers,
    projectiles: list[Projectile],
    dt: float,
    obstacles: ObstacleMap | None = None,
) -> list[Projectile]:
    """Dispara las armas, mueve los proyectiles y aplica impactos.

    Las armas no apuntan a enemigos detrás de un muro, y un proyectil que entra
    en un muro se pierde sin golpear a nadie.

    Devuelve los proyectiles que siguen vivos (con tope MAX_PROJECTILES).
    """
    sees = partial(clear_line, obstacles) if obstacles is not None else None
    for weapon in weapons:
        for proj in weapon.update(dt, player, enemies, mods, sees):
            if len(projectiles) < combat_config.MAX_PROJECTILES:
                projectiles.append(proj)
    for proj in projectiles:
        proj.update(dt)
        if obstacles is not None and obstacles.point_blocked(proj.x, proj.y):
            proj.alive = False
    resolve_hits(projectiles, enemies)
    return [pr for pr in projectiles if pr.alive]


def split_dead(enemies: Iterable[Enemy]) -> tuple[list[Enemy], list[Enemy]]:
    """(vivos, muertos), conservando el orden."""
    alive: list[Enemy] = []
    dead: list[Enemy] = []
    for e in enemies:
        (alive if e.alive else dead).append(e)
    return alive, dead


def contact_damage(enemies: Iterable[Enemy], player: Player) -> Enemy | None:
    """El primer enemigo que toca al jugador le pega (uno por ventana de invulnerabilidad).

    Devuelve el enemigo que le pegó (None si ninguno).
    """
    for e in enemies:
        # Embistiendo (enemigo con movimiento charge o patrón charge del jefe): otra causa.
        cause = damage_causes.CHARGE if e.charge_left > 0 else damage_causes.CONTACT
        if e.touches(player.x, player.y, player.radius) and player.take_damage(e.damage, cause):
            return e
    return None
