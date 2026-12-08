"""Oleadas y escalado: qué rige en cada nivel de juego. Sin dibujado."""

import math
import random
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, replace

from game.world import wave_defs
from game.world.wave_defs import QuotaDef, ScalingDef, WaveDef


@dataclass(frozen=True)
class EnemyScaling:
    """Multiplicadores de los enemigos que aparecen en un nivel."""

    hp_mult: float = 1.0
    damage_mult: float = 1.0
    speed_mult: float = 1.0
    speed_cap: float = float("inf")

    def speed(self, base: float) -> float:
        """Velocidad escalada; el tope frena el escalado pero nunca baja la base."""
        return max(base, min(base * self.speed_mult, self.speed_cap))

    def damage(self, base: int) -> int:
        return round(base * self.damage_mult)


def _require_level(level: int) -> None:
    if level < 1:
        raise ValueError(f"nivel de juego inválido: {level}")


def wave_for_level(level: int, waves: Sequence[WaveDef] | None = None) -> WaveDef:
    """Parámetros de spawn vigentes en el nivel de juego `level`."""
    waves = wave_defs.WAVES if waves is None else waves
    _require_level(level)
    current = waves[0]
    for row in waves:
        if row.level <= level:
            current = row
        else:
            break

    last = waves[-1]
    if current is not last:
        return current
    steps = level - last.level  # modo infinito
    return replace(
        last,
        spawn_interval=max(
            wave_defs.MIN_SPAWN_INTERVAL,
            last.spawn_interval * wave_defs.ENDLESS_INTERVAL_FACTOR**steps,
        ),
    )


def scaling_for_level(level: int, scaling: ScalingDef | None = None) -> EnemyScaling:
    s = wave_defs.SCALING if scaling is None else scaling
    _require_level(level)
    n = level - 1
    return EnemyScaling(
        hp_mult=1 + s.hp_per_level * n,
        damage_mult=1 + s.damage_per_level * n,
        speed_mult=1 + s.speed_per_level * n,
        speed_cap=s.speed_cap,
    )


def kill_quota(level: int, quota: QuotaDef | None = None) -> int:
    """Kills que pide el nivel `level` para pasar al siguiente."""
    q = wave_defs.QUOTA if quota is None else quota
    _require_level(level)
    return q.per_tier * ((level - 1) // q.tier_size + 1)


def enemies_for_level(level: int, quota: QuotaDef | None = None) -> int:
    """Enemigos que aparecen en el nivel `level` (no los de jefe): la cuota más el margen."""
    q = wave_defs.QUOTA if quota is None else quota
    # El redondeo evita que 70 × 1.4 = 98.00000000000001 suba a 99.
    return math.ceil(round(kill_quota(level, q) * q.enemy_margin, 9))


def is_boss_level(level: int) -> bool:
    return level % wave_defs.BOSS_EVERY == 0


def unlock_level(kind: str, waves: Sequence[WaveDef] | None = None) -> int | None:
    """Primer nivel de juego en el que aparece `kind` (None si nunca)."""
    waves = wave_defs.WAVES if waves is None else waves
    return next((w.level for w in waves if kind in w.weights), None)


def pick_enemy_kind(weights: Mapping[str, float], rng: random.Random) -> str:
    kinds = list(weights)
    return rng.choices(kinds, weights=[weights[k] for k in kinds])[0]
