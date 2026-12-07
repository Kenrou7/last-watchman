"""Generación de jefes por nivel: la misma semilla (solo el nivel) da siempre el mismo jefe.

El jefe del nivel 30 tiene el mismo nombre, aspecto, stats y patrones en
cualquier partida: si el jugador pierde, vuelve más fuerte contra el mismo rival.
"""

import random
from dataclasses import dataclass

from game.bosses import boss_defs
from game.bosses.boss_defs import BossTierDef
from game.bosses.looks import BossLook, look_for_level
from game.i18n import t
from game.render.palette import Color
from game.world import wave_defs
from game.world.waves import is_boss_level, wave_for_level


@dataclass(frozen=True)
class BossSpec:
    level: int
    tier: BossTierDef
    title_key: str  # clave de `boss.title.<x>` (game/i18n)
    place_key: str  # clave de `boss.place.<x>`; "" = sin lugar
    look: BossLook  # silueta y rasgos (game/bosses/looks.py)
    color: Color
    radius: float
    hp: float
    damage: int
    damage_mult: float  # también multiplica el daño de los patrones
    speed: float
    phases: tuple[tuple[str, ...], ...]  # set de patrones de cada fase, en orden de uso
    minion: str  # tipo de enemigo que invoca (de los que ya salen en su nivel)

    @property
    def name(self) -> str:
        """ "Señor de los osarios" / "Lord of the Ossuaries", en el idioma activo."""
        title = t(f"boss.title.{self.title_key}")
        return f"{title} {t(f'boss.place.{self.place_key}')}" if self.place_key else title

    @property
    def label(self) -> str:
        """Nombre y categoría, para la barra de vida."""
        return f"{self.name} · {self.tier.name}"

    @property
    def title(self) -> str:
        """Aviso de entrada: "Nivel 50 · Super jefe: Señor de los osarios"."""
        return t("boss.intro", level=self.level, tier=self.tier.name, name=self.name)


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
        # Mismo orden de tiradas que cuando el nombre era texto: mismos jefes por nivel.
        title_key=rng.choice(tier.titles),
        place_key=place,
        look=look_for_level(level),
        color=rng.choice(tier.robes),
        radius=tier.radius * rng.uniform(1 - jitter, 1 + jitter),
        hp=tier.hp * (1 + s.hp_per_level * steps),
        damage=round(tier.damage * damage_mult),
        damage_mult=damage_mult,
        speed=tier.speed,
        phases=_phase_sets(tier, rng),
        minion=rng.choice(sorted(wave_for_level(level).weights)),
    )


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
