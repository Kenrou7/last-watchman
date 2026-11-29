"""Oleadas: qué rige en cada momento de la partida. Sin dibujado."""

import random

from game import wave_defs


def wave_at(t: float, waves: list[dict] | None = None) -> dict:
    """Parámetros de spawn vigentes en el segundo t (copia, se puede modificar)."""
    waves = wave_defs.WAVES if waves is None else waves
    if t < 0:
        raise ValueError(f"tiempo negativo: {t}")
    current = waves[0]
    for row in waves:
        if row["start"] <= t:
            current = row
        else:
            break
    wave = {**current, "weights": dict(current["weights"])}

    last = waves[-1]
    if current is last:  # modo infinito
        steps = int((t - last["start"]) // wave_defs.ENDLESS_STEP)
        wave["spawn_interval"] = max(
            wave_defs.MIN_SPAWN_INTERVAL,
            last["spawn_interval"] * wave_defs.ENDLESS_INTERVAL_FACTOR**steps,
        )
        wave["hp_mult"] = last["hp_mult"] + wave_defs.ENDLESS_HP_INCREMENT * steps
    return wave


def pick_enemy_kind(weights: dict[str, float], rng: random.Random) -> str:
    kinds = list(weights)
    return rng.choices(kinds, weights=[weights[k] for k in kinds])[0]
