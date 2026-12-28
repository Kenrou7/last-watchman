"""Efectos de las habilidades activas: bobina, mortero y campana. Sin dibujado.

Cada efecto es una función `(params, ctx) -> bool` en SKILL_EFFECTS, elegida
por `SkillDef.effect` (datos en game/skills/skill_defs.py). Devuelve si la habilidad
se usó: sin objetivo no se gasta la recarga. Lo que queda en el mapa (frascos
en vuelo, charcos de fuego, rayos y ondas para dibujar) vive en `SkillField`.

El jefe recibe el daño pero es inmune al aturdimiento y al empuje: lo mueve su
pelea (game/bosses/fight.py), no el movimiento común.
"""

import math
from collections.abc import Callable, Iterable, Sequence
from dataclasses import dataclass, field
from typing import Any

from game.combat.weapons import LineOfSight, nearest_enemy
from game.core.validation import require_known
from game.entities.enemy import Enemy
from game.skills import skill_config
from game.skills.skill_defs import SKILL_DEFS, BellParams, CoilParams, MortarParams, SkillDef

Vec = tuple[float, float]

MAX_DENSITY_CANDIDATES = 48  # enemigos que se prueban como centro de la zona más densa


@dataclass
class Shell:
    """Frasco del mortero en vuelo: no choca con nada hasta caer en `target`."""

    start: Vec
    target: Vec
    params: MortarParams
    elapsed: float = 0.0

    @property
    def progress(self) -> float:
        return min(1.0, self.elapsed / self.params.flight_time)

    @property
    def ground(self) -> Vec:
        """Posición en el suelo (donde se dibuja la sombra)."""
        t = self.progress
        (x0, y0), (x1, y1) = self.start, self.target
        return x0 + (x1 - x0) * t, y0 + (y1 - y0) * t

    @property
    def altitude(self) -> float:
        """Altura sobre el suelo: parábola que sube y baja (0 al salir y al caer)."""
        t = self.progress
        return 4 * self.params.arc_height * t * (1 - t)


@dataclass
class Puddle:
    """Charco: golpea cada `tick` s a los enemigos dentro del radio. De fuego (mortero)
    o bendito (agua bendita): solo cambia cómo se dibuja."""

    x: float
    y: float
    radius: float
    damage: float  # por golpe
    tick: float
    left: float
    timer: float = 0.0
    kind: str = "fire"  # "fire" o "holy"


@dataclass
class Flash:
    """Rayo o onda: solo para dibujar, dura `left` s."""

    kind: str  # "arc" (rayo), "bell" (onda), "blast" (explosión) o "flare" (bengala)
    points: tuple[Vec, ...]  # rayo: el recorrido; onda y explosión: el centro
    radius: float
    left: float
    duration: float


@dataclass
class SkillField:
    shells: list[Shell] = field(default_factory=list)
    puddles: list[Puddle] = field(default_factory=list)
    flashes: list[Flash] = field(default_factory=list)

    def update(self, enemies: Sequence[Enemy], dt: float) -> None:
        """Avanza frascos (al caer explotan y dejan un charco), charcos y destellos."""
        for shell in self.shells:
            shell.elapsed += dt
            if shell.progress >= 1.0:
                self._land(shell, enemies)
        self.shells = [s for s in self.shells if s.progress < 1.0]
        for puddle in self.puddles:
            _burn(puddle, enemies, dt)
        self.puddles = [p for p in self.puddles if p.left > 0]
        for f in self.flashes:
            f.left -= dt
        self.flashes = [f for f in self.flashes if f.left > 0]

    def flash(self, kind: str, points: tuple[Vec, ...], radius: float = 0.0) -> None:
        duration = skill_config.SKILL_FLASH_TIME
        self.flashes.append(Flash(kind, points, radius, duration, duration))

    def _land(self, shell: Shell, enemies: Sequence[Enemy]) -> None:
        p = shell.params
        x, y = shell.target
        self.blast(enemies, x, y, p.blast_radius, p.damage)
        self.puddles.append(
            Puddle(x, y, p.fire_radius, p.fire_dps * p.fire_tick, p.fire_tick, p.fire_time)
        )

    def blast(  # noqa: PLR0913, PLR0917 - centro, radio y daño de la explosión
        self, enemies: Sequence[Enemy], x: float, y: float, radius: float, damage: float
    ) -> None:
        """Explosión inmediata: daña a los del radio y deja el destello (el mortero y el frasco)."""
        for e in in_radius(enemies, x, y, radius):
            e.take_damage(damage)
        self.flash("blast", ((x, y),), radius)


def _burn(puddle: Puddle, enemies: Sequence[Enemy], dt: float) -> None:
    """Golpea al nacer y después cada `tick` s (a lo sumo una vez por frame)."""
    puddle.timer -= dt
    if puddle.timer <= 0:
        puddle.timer += puddle.tick
        for e in in_radius(enemies, puddle.x, puddle.y, puddle.radius):
            e.take_damage(puddle.damage)
    puddle.left -= dt


@dataclass(frozen=True)
class SkillContext:
    """Lo que una habilidad lee del estado al usarse."""

    origin: Vec  # el jugador
    enemies: Sequence[Enemy]
    boss: Enemy | None
    sees: LineOfSight
    field: SkillField


def in_radius(enemies: Iterable[Enemy], x: float, y: float, radius: float) -> list[Enemy]:
    """Los enemigos vivos cuyo cuerpo toca el círculo (x, y, radius)."""
    return [e for e in enemies if e.hp > 0 and e.touches(x, y, radius)]


# --- Bobina de descarga ----------------------------------------------------------


def chain_targets(
    origin: Vec, enemies: Sequence[Enemy], p: CoilParams, sees: LineOfSight | None = None
) -> list[Enemy]:
    """El más cercano a la vista y, desde cada uno, el más cercano sin tocar (hasta `targets`)."""
    first = nearest_enemy(*origin, enemies, p.range, sees)
    if first is None:
        return []
    chain = [first]
    while len(chain) < p.targets:
        cur = chain[-1]
        rest = (e for e in enemies if e not in chain)
        nxt = nearest_enemy(cur.x, cur.y, rest, p.jump_radius)
        if nxt is None:
            break
        chain.append(nxt)
    return chain


def _chain_lightning(p: CoilParams, ctx: SkillContext) -> bool:
    chain = chain_targets(ctx.origin, ctx.enemies, p, ctx.sees)
    if not chain:
        return False
    for e in chain:
        e.take_damage(p.damage)
        if e is not ctx.boss:
            e.stun_for(p.stun)
    ctx.field.flash("arc", (ctx.origin, *((e.x, e.y) for e in chain)))
    return True


# --- Mortero de aceite -----------------------------------------------------------


def densest_point(origin: Vec, enemies: Sequence[Enemy], p: MortarParams) -> Vec | None:
    """Centro del grupo más denso: el enemigo de la franja [min_range, max_range] con más
    enemigos a menos de `blast_radius`. Sin nadie en la franja, el más denso más cerca.

    Se prueban a lo sumo MAX_DENSITY_CANDIDATES centros (repartidos), para no
    hacer cientos × cientos distancias en el navegador.
    """
    ox, oy = origin
    alive = [e for e in enemies if e.hp > 0]
    near = [e for e in alive if math.hypot(e.x - ox, e.y - oy) <= p.max_range]
    band = [e for e in near if math.hypot(e.x - ox, e.y - oy) >= p.min_range]
    candidates = band or near
    if not candidates:
        return None
    step = max(1, math.ceil(len(candidates) / MAX_DENSITY_CANDIDATES))
    r2 = p.blast_radius * p.blast_radius
    best = max(
        candidates[::step],
        key=lambda c: sum(1 for e in alive if (e.x - c.x) ** 2 + (e.y - c.y) ** 2 <= r2),
    )
    return best.x, best.y


def _mortar(p: MortarParams, ctx: SkillContext) -> bool:
    target = densest_point(ctx.origin, ctx.enemies, p)
    if target is None:
        return False
    ctx.field.shells.append(Shell(ctx.origin, target, p))
    return True


# --- Campana del sereno ----------------------------------------------------------


def _bell(p: BellParams, ctx: SkillContext) -> bool:
    """Siempre suena (aunque no haya nadie): daño y empuje hacia afuera."""
    ox, oy = ctx.origin
    speed = p.knockback / p.knock_time
    for e in in_radius(ctx.enemies, ox, oy, p.radius):
        e.take_damage(p.damage)
        if e is ctx.boss:
            continue
        dx, dy = e.x - ox, e.y - oy
        d = math.hypot(dx, dy)
        ux, uy = (dx / d, dy / d) if d > 1e-6 else (1.0, 0.0)
        e.knock_back(ux * speed, uy * speed, p.knock_time)
    ctx.field.flash("bell", (ctx.origin,), p.radius)
    return True


SkillEffect = Callable[[Any, SkillContext], bool]

SKILL_EFFECTS: dict[str, SkillEffect] = {
    "chain_lightning": _chain_lightning,
    "mortar": _mortar,
    "bell": _bell,
}


def validate_effects(defs: dict[str, SkillDef]) -> None:
    """Cada habilidad usa un efecto que existe en SKILL_EFFECTS."""
    for sid, d in defs.items():
        require_known(f"habilidad {sid!r}", "effect", d.effect, SKILL_EFFECTS)


validate_effects(SKILL_DEFS)  # al importar: falla al arrancar, no al usar la habilidad
