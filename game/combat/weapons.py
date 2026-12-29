"""Armas: clase base, implementaciones por tipo y proyectiles. Sin dibujado."""

import math
from collections.abc import Callable, Iterable, Mapping
from typing import Protocol

from game.combat.weapon_defs import WEAPON_DEFS, WeaponDef
from game.core.validation import require_known
from game.entities.enemy import Enemy
from game.progression.upgrades import Modifiers

NO_MODS = Modifiers()


class Positioned(Protocol):
    """Lo que un arma necesita de su dueño: la posición."""

    x: float
    y: float


class Projectile:
    __slots__ = (
        "x",
        "y",
        "vx",
        "vy",
        "damage",
        "radius",
        "max_distance",
        "traveled",
        "alive",
        "pierce",
        "hit",
    )

    def __init__(  # noqa: PLR0913, PLR0917 - estado completo del proyectil al nacer
        self,
        x: float,
        y: float,
        vx: float,
        vy: float,
        damage: float,
        radius: float,
        max_distance: float,
        pierce: int = 0,
    ) -> None:
        self.x, self.y = x, y
        self.vx, self.vy = vx, vy
        self.damage = damage
        self.radius = radius
        self.max_distance = max_distance
        self.traveled = 0.0
        self.alive = True
        self.pierce = pierce  # enemigos que todavía puede atravesar
        self.hit: list[Enemy] = []  # ya golpeados: no les pega dos veces al atravesarlos

    def update(self, dt: float) -> None:
        self.x += self.vx * dt
        self.y += self.vy * dt
        self.traveled += math.hypot(self.vx, self.vy) * dt
        if self.traveled >= self.max_distance:
            self.alive = False


# ¿Se ve (x1, y1) desde (x0, y0)? Lo da el mapa de obstáculos (game/world/navigation.py).
LineOfSight = Callable[[float, float, float, float], bool]

SIGHT_CANDIDATES = 6  # enemigos más cercanos a los que se les mira la línea de vista


def nearest_enemy(
    x: float,
    y: float,
    enemies: Iterable[Enemy],
    max_range: float,
    sees: LineOfSight | None = None,
) -> Enemy | None:
    """El enemigo vivo más cercano a (x, y) dentro de max_range, o None.

    Con `sees`, el más cercano que no esté detrás de un muro (entre los
    SIGHT_CANDIDATES más cercanos, para no trazar una línea por enemigo).
    """
    r2 = max_range * max_range
    in_range = []
    for e in enemies:
        if e.hp <= 0:
            continue
        d2 = (e.x - x) ** 2 + (e.y - y) ** 2
        if d2 <= r2:
            in_range.append((d2, e))
    if not in_range:
        return None
    if sees is None:
        return min(in_range, key=lambda t: t[0])[1]
    in_range.sort(key=lambda t: t[0])
    return next((e for _, e in in_range[:SIGHT_CANDIDATES] if sees(x, y, e.x, e.y)), None)


class Weapon:
    """Clase base. Cada subclase lee sus atributos de `stats` (una entrada de WEAPON_DEFS)."""

    def __init__(self, weapon_id: str, stats: WeaponDef) -> None:
        self.id = weapon_id
        self.stats = stats
        self.cooldown_left = 0.0

    def damage(self, mods: Modifiers = NO_MODS) -> float:
        """Daño por impacto con los modificadores del jugador."""
        return self.stats.damage * mods.damage_mult

    def cooldown(self, mods: Modifiers = NO_MODS) -> float:
        """Segundos entre disparos con la cadencia del jugador."""
        return self.stats.cooldown / mods.fire_rate_mult

    def update(
        self,
        dt: float,
        owner: Positioned,
        enemies: Iterable[Enemy],
        mods: Modifiers = NO_MODS,
        sees: LineOfSight | None = None,
    ) -> list[Projectile]:
        """Avanza el arma; devuelve los proyectiles nuevos que dispare.

        `mods` son los modificadores del jugador (daño, cadencia, proyectiles extra);
        `sees`, la línea de vista para no apuntar a enemigos detrás de un muro.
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
        sees: LineOfSight | None = None,
    ) -> list[Projectile]:
        self.cooldown_left = max(0.0, self.cooldown_left - dt)
        if self.cooldown_left > 0:
            return []
        s = self.stats
        target = nearest_enemy(owner.x, owner.y, enemies, s.range, sees)
        if target is None:
            return []  # sin objetivo no dispara y queda listo para el próximo frame
        self.cooldown_left = self.cooldown(mods)
        base_angle = math.atan2(target.y - owner.y, target.x - owner.x)
        count = 1 + mods.extra_projectiles
        # Escala con el jugador para que nunca alcance sus balas; el alcance es en px, no cambia.
        speed = s.projectile_speed * mods.move_speed_mult
        damage = self.damage(mods)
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
                    mods.pierce,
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
    """Cada proyectil golpea a los enemigos que toca (una vez a cada uno) y
    desaparece al golpear a uno más de los que puede atravesar."""
    for p in projectiles:
        if not p.alive:
            continue
        for e in enemies:
            if e.hp > 0 and e not in p.hit and e.touches(p.x, p.y, p.radius):
                e.take_damage(p.damage)
                if p.pierce == 0:
                    p.alive = False
                    break
                p.pierce -= 1
                p.hit.append(e)
