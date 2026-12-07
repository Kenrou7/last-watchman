"""Pelea contra el jefe del nivel: fases, slots de patrones y movimiento. Sin dibujado.

El jefe es un `Enemy` más en la lista de enemigos (recibe disparos, empuja y
hace daño de contacto), pero lo mueve y lo hace atacar esta clase, no
game/entities/enemy_movement.py ni game/entities/enemy_attacks.py. Cada slot corre un patrón a la
vez, en el orden del set de la fase actual, salteando los que ya corren en otro
slot. Al cruzar un umbral de vida cambia la fase y, con ella, el set.
"""

from collections.abc import Iterator
from dataclasses import dataclass, field

from game.bosses import boss_defs
from game.bosses.boss_defs import BOSS_KIND, PATTERNS
from game.bosses.gen import BossSpec, phase_for
from game.bosses.patterns import PATTERN_FNS, Caster, FightContext, Hazard
from game.entities import entity_config
from game.entities.enemy import Enemy
from game.entities.enemy_attacks import Waypoint
from game.entities.enemy_movement import dash
from game.world.obstacles import ObstacleMap

RETRY = 0.2  # s hasta reintentar si todos los patrones del set están ocupados


@dataclass
class Slot:
    cooldown: float
    cursor: int = 0  # próximo patrón del set de la fase
    pattern: str | None = None  # el que corre ahora
    timer: float = 0.0  # s de aviso o de efecto activo que quedan
    hazards: list[Hazard] = field(default_factory=list)

    @property
    def warning(self) -> bool:
        return self.pattern is not None and any(h.warning for h in self.hazards)


def build_boss(spec: BossSpec, x: float, y: float) -> Enemy:
    return Enemy(
        x,
        y,
        spec.speed,
        spec.radius,
        spec.damage,
        hp=spec.hp,
        flash_time=entity_config.HIT_FLASH_TIME,
        kind=BOSS_KIND,
        xp=0,
    )


class BossFight:
    def __init__(self, spec: BossSpec, boss: Enemy) -> None:
        self.spec = spec
        self.boss = boss
        self.phase = 0
        self.intro_left = boss_defs.INTRO_TIME
        self.uses = 0
        self.slots = [
            Slot(boss_defs.FIRST_ATTACK + i * boss_defs.SLOT_STAGGER)
            for i in range(spec.tier.slots)
        ]

    @property
    def patterns(self) -> tuple[str, ...]:
        """Set de patrones de la fase actual."""
        return self.spec.phases[self.phase]

    @property
    def hazards(self) -> Iterator[Hazard]:
        for slot in self.slots:
            yield from slot.hazards

    def update(self, ctx: FightContext, dt: float) -> None:
        self.intro_left = max(0.0, self.intro_left - dt)
        phase = phase_for(self.boss.hp / self.boss.max_hp, self.spec.tier)
        if phase != self.phase:
            self.phase = phase
            for slot in self.slots:
                slot.cursor = 0
        for slot in self.slots:
            self._update_slot(slot, ctx, dt)
        # El anillo de aviso de la carta 18 se dibuja alrededor del jefe mientras avisa.
        self.boss.windup = max((s.timer for s in self.slots if s.warning), default=0.0)

    def move(
        self, target: tuple[float, float], waypoint: Waypoint, obstacles: ObstacleMap, dt: float
    ) -> None:
        """Embiste si está embistiendo; quieto si un patrón lo ancla; si no, persigue."""
        b = self.boss
        if b.charge_left > 0:
            dash(b, PATTERNS["charge"].speed * self.spec.tier.tempo, obstacles, dt)
        elif not any(s.pattern and PATTERN_FNS[s.pattern].roots for s in self.slots):
            b.chase(*waypoint(b.x, b.y, *target), dt)

    def _caster(self, ctx: FightContext) -> Caster:
        return Caster(self.boss, self.spec, ctx, self.uses)

    def _update_slot(self, slot: Slot, ctx: FightContext, dt: float) -> None:
        if slot.pattern is None:
            slot.cooldown -= dt
            if slot.cooldown <= 0:
                self._begin(slot, ctx)
            return
        fns, d = PATTERN_FNS[slot.pattern], PATTERNS[slot.pattern]
        slot.timer -= dt
        if slot.warning:
            if slot.timer > 0:
                return
            fns.fire(self._caster(ctx), d, slot.hazards)
            if d.duration > 0:
                slot.timer = d.duration
            else:
                self._end(slot, d.cooldown)
            return
        if fns.tick is not None:
            fns.tick(self._caster(ctx), d, slot.hazards, dt)
        if slot.timer <= 0:
            self._end(slot, d.cooldown)

    def _begin(self, slot: Slot, ctx: FightContext) -> None:
        busy = {s.pattern for s in self.slots}
        if self.boss.charge_left > 0:
            busy.add("charge")
        names = self.patterns
        for k in range(len(names)):
            name = names[(slot.cursor + k) % len(names)]
            if name not in busy:
                slot.cursor = (slot.cursor + k + 1) % len(names)
                slot.pattern = name
                slot.timer = PATTERNS[name].windup
                slot.hazards = PATTERN_FNS[name].start(self._caster(ctx), PATTERNS[name])
                self.uses += 1
                return
        slot.cooldown = RETRY

    def _end(self, slot: Slot, cooldown: float) -> None:
        slot.pattern = None
        slot.hazards = []
        slot.cooldown = cooldown / self.spec.tier.tempo
