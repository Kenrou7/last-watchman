"""Oleadas: qué rige en cada momento de la partida. Sin dibujado."""

import random
from collections.abc import Mapping, Sequence
from dataclasses import replace

from game import wave_defs
from game.wave_defs import WaveDef


def wave_at(t: float, waves: Sequence[WaveDef] | None = None) -> WaveDef:
    """Parámetros de spawn vigentes en el segundo t."""
    waves = wave_defs.WAVES if waves is None else waves
    if t < 0:
        raise ValueError(f"tiempo negativo: {t}")
    current = waves[0]
    for row in waves:
        if row.start <= t:
            current = row
        else:
            break

    last = waves[-1]
    if current is not last:
        return current
    steps = int((t - last.start) // wave_defs.ENDLESS_STEP)  # modo infinito
    return replace(
        last,
        spawn_interval=max(
            wave_defs.MIN_SPAWN_INTERVAL,
            last.spawn_interval * wave_defs.ENDLESS_INTERVAL_FACTOR**steps,
        ),
        hp_mult=last.hp_mult + wave_defs.ENDLESS_HP_INCREMENT * steps,
    )


def pick_enemy_kind(weights: Mapping[str, float], rng: random.Random) -> str:
    kinds = list(weights)
    return rng.choices(kinds, weights=[weights[k] for k in kinds])[0]
