"""Armas: clase base, implementaciones por tipo y proyectiles. Sin dibujado."""

import math
from collections.abc import Iterable, Mapping
from typing import Protocol

from game.enemy import Enemy
from game.upgrades import Modifiers
from game.validation import require_known
from game.weapon_defs import WEAPON_DEFS, WeaponDef

NO_MODS = Modifiers()


class Positioned(Protocol):
    """Lo que un arma necesita de su dueño: la posición."""

    x: float
    y: float


class Projectile:
    __slots__ = ("x", "y", "vx", "vy", "damage", "radius", "max_distance", "traveled", "alive")

    def __init__(  # noqa: PLR0913, PLR0917 - estado completo del proyectil al nacer
        self,
        x: float,
        y: float,
        vx: float,
        vy: float,
        damage: float,
        radius: float,
        max_distance: float,
    ) -> None:
        self.x, self.y = x, y
        self.vx, self.vy = vx, vy
        self.damage = damage
        self.radius = radius
        self.max_distance = max_distance
        self.traveled = 0.0
        self.alive = True

    def update(self, dt: float) -> None:
        self.x += self.vx * dt
        self.y += self.vy * dt
        self.traveled += math.hypot(self.vx, self.vy) * dt
        if self.traveled >= self.max_distance:
            self.alive = False


def nearest_enemy(x: float, y: float, enemies: Iterable[Enemy], max_range: float) -> Enemy | None:
    """El enemigo vivo más cercano a (x, y) dentro de max_range, o None."""
    best: Enemy | None = None
    best_d2 = max_range * max_range
    for e in enemies:
        if e.hp <= 0:
            continue
        d2 = (e.x - x) ** 2 + (e.y - y) ** 2
        if d2 <= best_d2:
            best, best_d2 = e, d2
    return best


class Weapon:
    """Clase base. Cada subclase lee sus atributos de `stats` (una entrada de WEAPON_DEFS)."""

    def __init__(self, weapon_id: str, stats: WeaponDef) -> None:
        self.id = weapon_id
        self.stats = stats
        self.cooldown_left = 0.0

    def update(
        self,
        dt: float,
        owner: Positioned,
        enemies: Iterable[Enemy],
        mods: Modifiers = NO_MODS,
    ) -> list[Projectile]:
        """Avanza el arma; devuelve los proyectiles nuevos que dispare.

        `mods` son los modificadores del jugador (daño, cadencia, proyectiles extra).
        """
        raise NotImplementedError


class ProjectileWeapon(Weapon):
    """Dispara al enemigo más cercano dentro del alcance; con proyectiles extra, en abanico."""

    def update(
        self,
        dt: float,
        owner: Positioned,
        enemies: Iterable[Enemy],
        mods: Modifiers = NO_MODS,
    ) -> list[Projectile]:
        self.cooldown_left = max(0.0, self.cooldown_left - dt)
        if self.cooldown_left > 0:
            return []
        s = self.stats
        target = nearest_enemy(owner.x, owner.y, enemies, s.range)
        if target is None:
            return []  # sin objetivo no dispara y queda listo para el próximo frame
        self.cooldown_left = s.cooldown / mods.fire_rate_mult
        base_angle = math.atan2(target.y - owner.y, target.x - owner.x)
        count = 1 + mods.extra_projectiles
        speed = s.projectile_speed
        damage = s.damage * mods.damage_mult
        shots = []
        for i in range(count):
            angle = base_angle + (i - (count - 1) / 2) * s.spread
            shots.append(
                Projectile(
                    owner.x,
                    owner.y,
                    math.cos(angle) * speed,
                    math.sin(angle) * speed,
                    damage,
                    s.projectile_radius,
                    s.range,
                )
            )
        return shots


WEAPON_KINDS: dict[str, type[Weapon]] = {
    "projectile": ProjectileWeapon,
}


WeaponDefs = Mapping[str, WeaponDef]


def validate_kinds(defs: WeaponDefs) -> None:
    """Cada arma usa un `kind` que existe en WEAPON_KINDS."""
    for wid, d in defs.items():
        require_known(f"arma {wid!r}", "kind", d.kind, WEAPON_KINDS)


validate_kinds(WEAPON_DEFS)  # al importar: falla al arrancar, no al equipar el arma


def create_weapon(weapon_id: str, defs: WeaponDefs | None = None) -> Weapon:
    defs = WEAPON_DEFS if defs is None else defs
    stats = defs[weapon_id]
    return WEAPON_KINDS[stats.kind](weapon_id, stats)


def resolve_hits(projectiles: list[Projectile], enemies: Iterable[Enemy]) -> None:
    """Cada proyectil golpea al primer enemigo que toca y desaparece."""
    for p in projectiles:
        if not p.alive:
            continue
        for e in enemies:
            if e.hp > 0 and e.touches(p.x, p.y, p.radius):
                e.take_damage(p.damage)
                p.alive = False
                break
