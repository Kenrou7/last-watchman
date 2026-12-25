"""Patrones de ataque de los jefes: aviso → efecto. Sin dibujado.

Cada patrón es un `PatternFns` en `PATTERN_FNS`, por el nombre de su
`PatternDef` (datos en game/bosses/boss_defs.py):
  start: arma los avisos (`Hazard` con `warning=True`). Nunca hace daño.
  fire:  al terminar el aviso, el efecto: proyectiles, embestida, súbditos, o
         activa los avisos (zona, rayo).
  tick:  mientras el efecto está activo (`duration` > 0): el daño de zonas y rayos.
Todo lo que daña pasa antes por `start`: nada de daño sin aviso.
"""

import math
from collections.abc import Callable
from dataclasses import dataclass

from game.bosses.boss_defs import PATTERN_NAMES, PatternDef
from game.bosses.gen import BossSpec
from game.combat import damage_causes
from game.combat.weapons import Projectile
from game.core.validation import require_known
from game.entities.enemy import Enemy
from game.entities.enemy_attacks import shots_from
from game.entities.enemy_movement import GOLDEN_ANGLE
from game.entities.player import Player
from game.world.obstacles import ObstacleMap

Summon = Callable[[str, float, float], None]  # tipo, x, y


@dataclass
class Hazard:
    """Un aviso (warning) o el efecto activo de un patrón: lo que se dibuja y lo que daña.

    Círculo de `radius` en (x, y); o segmento desde (x, y) en `angle` de
    `length` px (embestida, ráfaga y rayo) con medio ancho `radius`.
    """

    pattern: str
    x: float
    y: float
    radius: float
    angle: float = 0.0
    length: float = 0.0
    warning: bool = True

    def hits(self, px: float, py: float, pr: float) -> bool:
        if self.length == 0:
            return math.hypot(px - self.x, py - self.y) < self.radius + pr
        ux, uy = math.cos(self.angle), math.sin(self.angle)
        along = max(0.0, min(self.length, (px - self.x) * ux + (py - self.y) * uy))
        return math.hypot(px - (self.x + ux * along), py - (self.y + uy * along)) < self.radius + pr


@dataclass(frozen=True)
class FightContext:
    """Lo que la pelea lee y modifica del estado en un frame."""

    player: Player
    obstacles: ObstacleMap
    projectiles: list[Projectile]  # proyectiles enemigos: los del jefe se agregan acá
    cap: int  # tope de proyectiles enemigos vivos
    summon: Summon


@dataclass(frozen=True)
class Caster:
    boss: Enemy
    spec: BossSpec
    ctx: FightContext
    uses: int  # patrones que lanzó el jefe en la pelea: rota zonas y súbditos

    @property
    def tempo(self) -> float:
        return self.spec.tier.tempo

    def aim(self) -> float:
        p = self.ctx.player
        return math.atan2(p.y - self.boss.y, p.x - self.boss.x)

    def fire_shots(self, d: PatternDef, angles: list[float]) -> None:
        shots = shots_from(
            self.boss,
            angles,
            d.speed * self.tempo,
            d.damage * self.spec.damage_mult,
            d.radius,
            d.distance,
        )
        room = max(0, self.ctx.cap - len(self.ctx.projectiles))
        self.ctx.projectiles.extend(shots[:room])

    def damage_player(self, d: PatternDef, hazards: list[Hazard], pattern: str) -> None:
        p = self.ctx.player
        if any(h.hits(p.x, p.y, p.radius) for h in hazards):
            p.take_damage(
                round(d.damage * self.spec.damage_mult), damage_causes.boss_pattern(pattern)
            )


Start = Callable[[Caster, PatternDef], list[Hazard]]
Fire = Callable[[Caster, PatternDef, list[Hazard]], None]
Tick = Callable[[Caster, PatternDef, list[Hazard], float], None]


def _around(cx: float, cy: float, n: int, dist: float, turn: float) -> list[tuple[float, float]]:
    return [
        (
            cx + math.cos(turn + 2 * math.pi * k / n) * dist,
            cy + math.sin(turn + 2 * math.pi * k / n) * dist,
        )
        for k in range(n)
    ]


# --- start: solo avisos ------------------------------------------------------


def _start_ring(c: Caster, d: PatternDef) -> list[Hazard]:
    return [Hazard("ring", c.boss.x, c.boss.y, c.boss.radius * 1.4)]


def _aim_line(c: Caster, length: float) -> list[Hazard]:
    """La línea de aviso marca hacia dónde va a salir: la dirección queda fija desde el aviso."""
    return [Hazard("line", c.boss.x, c.boss.y, c.boss.radius * 0.5, c.aim(), length)]


def _start_burst(c: Caster, d: PatternDef) -> list[Hazard]:
    return _aim_line(c, c.boss.radius * 4)


def _start_charge(c: Caster, d: PatternDef) -> list[Hazard]:
    return _aim_line(c, d.distance)


def _start_summon(c: Caster, d: PatternDef) -> list[Hazard]:
    points = _around(c.boss.x, c.boss.y, d.count, d.distance, c.uses * GOLDEN_ANGLE)
    return [Hazard("summon", x, y, d.radius) for x, y in points]


def _start_zone(c: Caster, d: PatternDef) -> list[Hazard]:
    p = c.ctx.player
    points = [(p.x, p.y), *_around(p.x, p.y, d.count - 1, d.distance, c.uses * GOLDEN_ANGLE)]
    return [Hazard("zone", x, y, d.radius) for x, y in points]


def _start_beam(c: Caster, d: PatternDef) -> list[Hazard]:
    return [Hazard("beam", c.boss.x, c.boss.y, d.radius, c.aim(), d.length)]


# --- fire: el efecto, al terminar el aviso ----------------------------------


def _fire_ring(c: Caster, d: PatternDef, hazards: list[Hazard]) -> None:
    base = c.aim()
    c.fire_shots(d, [base + 2 * math.pi * k / d.count for k in range(d.count)])


def _fire_burst(c: Caster, d: PatternDef, hazards: list[Hazard]) -> None:
    base = hazards[0].angle
    step = d.spread / (d.count - 1) if d.count > 1 else 0.0
    c.fire_shots(d, [base - d.spread / 2 + step * k for k in range(d.count)])


def _fire_charge(c: Caster, d: PatternDef, hazards: list[Hazard]) -> None:
    angle = hazards[0].angle
    c.boss.charge_x, c.boss.charge_y = math.cos(angle), math.sin(angle)
    c.boss.charge_left = d.distance


def _fire_summon(c: Caster, d: PatternDef, hazards: list[Hazard]) -> None:
    for h in hazards:
        c.ctx.summon(c.spec.minion, h.x, h.y)


def _activate(c: Caster, d: PatternDef, hazards: list[Hazard]) -> None:
    for h in hazards:
        h.warning = False


# --- tick: daño mientras está activo -----------------------------------------


def _tick_zone(c: Caster, d: PatternDef, hazards: list[Hazard], dt: float) -> None:
    c.damage_player(d, hazards, "zone")


def _tick_beam(c: Caster, d: PatternDef, hazards: list[Hazard], dt: float) -> None:
    sign = 1 if c.uses % 2 == 0 else -1  # alterna el sentido de giro
    for h in hazards:
        h.angle += sign * d.turn * c.tempo * dt
    c.damage_player(d, hazards, "beam")


@dataclass(frozen=True)
class PatternFns:
    start: Start
    fire: Fire
    tick: Tick | None = None
    roots: bool = False  # el jefe no se mueve mientras avisa o está activo


PATTERN_FNS: dict[str, PatternFns] = {
    "ring": PatternFns(_start_ring, _fire_ring, roots=True),
    "burst": PatternFns(_start_burst, _fire_burst, roots=True),
    "charge": PatternFns(_start_charge, _fire_charge, roots=True),
    "summon": PatternFns(_start_summon, _fire_summon),
    "zone": PatternFns(_start_zone, _activate, _tick_zone),
    "beam": PatternFns(_start_beam, _activate, _tick_beam, roots=True),
}

for _name in PATTERN_NAMES:  # al importar: falla al arrancar, no a mitad de partida
    require_known("patrones de jefe", "patrón", _name, PATTERN_FNS)
