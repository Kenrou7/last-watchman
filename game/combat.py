"""Combate: disparos, impactos, muertes y daño por contacto. Sin dibujado."""

from collections.abc import Iterable

from game import config
from game.enemy import Enemy
from game.player import Player
from game.upgrades import Modifiers
from game.weapons import Projectile, Weapon, resolve_hits


def update_projectiles(  # noqa: PLR0913, PLR0917 - lo que el combate lee del estado
    weapons: Iterable[Weapon],
    player: Player,
    enemies: list[Enemy],
    mods: Modifiers,
    projectiles: list[Projectile],
    dt: float,
) -> list[Projectile]:
    """Dispara las armas, mueve los proyectiles y aplica impactos.

    Devuelve los proyectiles que siguen vivos (con tope MAX_PROJECTILES).
    """
    for weapon in weapons:
        for proj in weapon.update(dt, player, enemies, mods):
            if len(projectiles) < config.MAX_PROJECTILES:
                projectiles.append(proj)
    for proj in projectiles:
        proj.update(dt)
    resolve_hits(projectiles, enemies)
    return [pr for pr in projectiles if pr.alive]


def split_dead(enemies: Iterable[Enemy]) -> tuple[list[Enemy], list[Enemy]]:
    """(vivos, muertos), conservando el orden."""
    alive: list[Enemy] = []
    dead: list[Enemy] = []
    for e in enemies:
        (alive if e.alive else dead).append(e)
    return alive, dead


def contact_damage(enemies: Iterable[Enemy], player: Player) -> None:
    """El primer enemigo que toca al jugador le pega (uno por ventana de invulnerabilidad)."""
    for e in enemies:
        if e.touches(player.x, player.y, player.radius) and player.take_damage(e.damage):
            return
