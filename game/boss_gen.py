"""Generación de jefes por nivel: la misma semilla (solo el nivel) da siempre el mismo jefe.

El jefe del nivel 30 tiene el mismo nombre, aspecto, stats y patrones en
cualquier partida: si el jugador pierde, vuelve más fuerte contra el mismo rival.
"""

import random
from dataclasses import dataclass

from game import boss_defs, wave_defs
from game.boss_defs import BossTierDef
from game.palette import Color
from game.waves import is_boss_level, wave_for_level


@dataclass(frozen=True)
class BossSpec:
    level: int
    tier: BossTierDef
    name: str
    shape: str  # silueta (boss_defs.BOSS_SHAPES)
    color: Color
    radius: float
    hp: float
    damage: int
    damage_mult: float  # también multiplica el daño de los patrones
    speed: float
    phases: tuple[tuple[str, ...], ...]  # set de patrones de cada fase, en orden de uso
    minion: str  # tipo de enemigo que invoca (de los que ya salen en su nivel)

    @property
    def label(self) -> str:
        """Nombre y categoría, para la barra de vida."""
        return f"{self.name} · {self.tier.label}"

    @property
    def title(self) -> str:
        """Aviso de entrada: "Nivel 50 · Super jefe: Señor de los osarios"."""
        return f"Nivel {self.level} · {self.tier.label}: {self.name}"


def tier_for_level(level: int) -> BossTierDef:
    """Categoría del jefe del nivel: la de mayor `every` que lo divide."""
    if not is_boss_level(level):
        raise ValueError(f"el nivel {level} no es de jefe")
    return next(t for t in boss_defs.TIERS if level % t.every == 0)


def phase_for(hp_ratio: float, tier: BossTierDef) -> int:
    """Índice de fase según la vida que le queda (0 = la primera)."""
    return sum(1 for threshold in tier.phases if hp_ratio <= threshold)


def generate_boss(level: int) -> BossSpec:
    tier = tier_for_level(level)
    rng = random.Random(level * boss_defs.BOSS_SEED_SALT)
    steps = level - wave_defs.BOSS_EVERY
    s = boss_defs.BOSS_SCALING
    damage_mult = 1 + s.damage_per_level * steps
    place = rng.choice(tier.places)
    jitter = boss_defs.SIZE_JITTER
    return BossSpec(
        level=level,
        tier=tier,
        name=f"{rng.choice(tier.titles)} {place}".strip(),
        shape=shape_for_level(level),
        color=rng.choice(tier.robes),
        radius=tier.radius * rng.uniform(1 - jitter, 1 + jitter),
        hp=tier.hp * (1 + s.hp_per_level * steps),
        damage=round(tier.damage * damage_mult),
        damage_mult=damage_mult,
        speed=tier.speed,
        phases=_phase_sets(tier, rng),
        minion=rng.choice(sorted(wave_for_level(level).weights)),
    )


def shape_for_level(level: int) -> str:
    """Silueta del jefe del nivel. Sale de su propia semilla: no altera el resto del jefe."""
    if not is_boss_level(level) or level <= 0:
        raise ValueError(f"el nivel {level} no es de jefe")
    block, pos = divmod(level // wave_defs.BOSS_EVERY - 1, len(boss_defs.BOSS_SHAPES))
    return boss_defs.BOSS_SHAPES[_block_order(block)[pos]]


def _block_order(block: int) -> list[int]:
    """Orden de las siluetas en un bloque, sin repetir la última del bloque anterior."""
    order = _shuffled(block)
    if block > 0 and order[0] == _shuffled(block - 1)[-1]:
        # Cambiar los dos primeros no toca el último (hay >= 3): el arreglo no se encadena.
        order[0], order[1] = order[1], order[0]
    return order


def _shuffled(block: int) -> list[int]:
    order = list(range(len(boss_defs.BOSS_SHAPES)))
    random.Random((block + 1) * boss_defs.BOSS_SHAPE_SALT).shuffle(order)
    return order


def _phase_sets(tier: BossTierDef, rng: random.Random) -> tuple[tuple[str, ...], ...]:
    """Un set por fase, cada uno distinto del anterior. El rayo, si lo tiene, sale al final."""
    pool = sorted(set(tier.patterns))
    count = len(tier.phases) + 1
    sets: list[tuple[str, ...]] = []
    for i in range(count):
        must_beam = i == count - 1 and "beam" in pool
        while True:
            pick = tuple(rng.sample(pool, tier.set_size))
            fresh = not sets or set(pick) != set(sets[-1])
            if fresh and (not must_beam or "beam" in pick):
                break
        sets.append(pick)
    return tuple(sets)
