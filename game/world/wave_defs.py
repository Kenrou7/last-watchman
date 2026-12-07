"""Niveles de juego: oleadas, cuota de kills, escalado de enemigos y jefes (datos de balance).

El nivel de juego (qué tan adentro de la necrópolis estás) sube al cumplir una
cuota de kills; es distinto del nivel del jugador (XP) y del de cada mejora.

Cada fila de WAVES rige desde su `level` hasta la siguiente:
  spawn_interval: s entre apariciones
  weights:        probabilidad relativa de cada tipo (claves de ENEMY_DEFS).
                  Un tipo se desbloquea en la primera fila que lo nombra.

Después de la última fila el intervalo sigue bajando por nivel (modo infinito).
La vida, el daño y la velocidad de los enemigos crecen con el nivel según
SCALING; la velocidad tiene tope para que siempre se pueda esquivar.
"""

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from types import MappingProxyType

from game.core.validation import (
    require,
    require_known,
    require_non_negative,
    require_positive,
)
from game.entities.enemy_defs import ENEMY_DEFS


@dataclass(frozen=True)
class WaveDef:
    level: int
    spawn_interval: float
    weights: Mapping[str, float]

    def __post_init__(self) -> None:
        owner = f"oleada nivel={self.level}"
        require(self.level >= 1, owner, "level debe ser >= 1")
        require_positive(owner, spawn_interval=self.spawn_interval)
        require(bool(self.weights), owner, "weights vacío")
        for kind, weight in self.weights.items():
            require_known(owner, "tipo de enemigo", kind, ENEMY_DEFS)
            require_positive(owner, **{f"weights[{kind}]": weight})
        # Inmutable como el resto de la definición.
        object.__setattr__(self, "weights", MappingProxyType(dict(self.weights)))


@dataclass(frozen=True)
class QuotaDef:
    """Cuota de kills y enemigos por nivel, fija dentro de cada tramo de niveles.

    per_tier:      kills que suma cada tramo (tramo 1 → per_tier, tramo 2 → 2 × per_tier…)
    tier_size:     niveles por tramo
    enemy_margin:  enemigos que aparecen en el nivel = cuota × margen (redondeado hacia arriba)
    """

    per_tier: int
    tier_size: int
    enemy_margin: float

    def __post_init__(self) -> None:
        require(self.per_tier >= 1, "cuota", "per_tier debe ser >= 1")
        require(self.tier_size >= 1, "cuota", "tier_size debe ser >= 1")
        require(self.enemy_margin >= 1, "cuota", "enemy_margin debe ser >= 1")


@dataclass(frozen=True)
class LevelBreakDef:
    """Corte al pasar de nivel: el botín vuela al jugador y cartel, sin enemigos nuevos.

    duration:      s del cartel "Nivel N" sin enemigos nuevos antes de arrancar el nivel siguiente
    magnet_speed:  px/s a los que gemas y monedas van solas hacia el jugador durante el corte
    """

    duration: float
    magnet_speed: float

    def __post_init__(self) -> None:
        require_positive("corte de nivel", duration=self.duration, magnet_speed=self.magnet_speed)


@dataclass(frozen=True)
class ScalingDef:
    """Multiplicadores de los enemigos: 1 + per_level * (nivel - 1).

    speed_cap: px/s; el escalado nunca lleva a un enemigo por encima de esto
    (los que ya son más rápidos de base no aceleran, pero tampoco se frenan).
    """

    hp_per_level: float
    damage_per_level: float
    speed_per_level: float
    speed_cap: float

    def __post_init__(self) -> None:
        owner = "escalado de enemigos"
        require_non_negative(
            owner,
            hp_per_level=self.hp_per_level,
            damage_per_level=self.damage_per_level,
            speed_per_level=self.speed_per_level,
        )
        require_positive(owner, speed_cap=self.speed_cap)


def validate_table(waves: Sequence[WaveDef]) -> None:
    """La tabla arranca en el nivel 1 y está ordenada por `level`."""
    require(bool(waves), "oleadas", "tabla vacía")
    require(waves[0].level == 1, "oleadas", "la primera fila debe ser el nivel 1")
    levels = [w.level for w in waves]
    require(levels == sorted(set(levels)), "oleadas", f"niveles no crecientes: {levels}")


WAVES: list[WaveDef] = [
    WaveDef(level=1, spawn_interval=1.5, weights={"basic": 1}),
    WaveDef(level=2, spawn_interval=1.2, weights={"basic": 3, "fast": 1}),
    WaveDef(level=3, spawn_interval=1.0, weights={"basic": 3, "fast": 1, "archer": 0.4}),
    WaveDef(level=5, spawn_interval=0.8, weights={"basic": 3, "fast": 2, "archer": 0.8}),
    WaveDef(
        level=6,
        spawn_interval=0.6,
        weights={"basic": 3, "fast": 2, "archer": 0.8, "wolf": 0.8},
    ),
    WaveDef(
        level=8,
        spawn_interval=0.45,
        weights={"basic": 2, "fast": 2, "tank": 1, "archer": 1, "wolf": 1},
    ),
    WaveDef(
        level=11,
        spawn_interval=0.35,
        weights={"basic": 2, "fast": 2, "tank": 2, "archer": 1.2, "wolf": 1.2},
    ),
]

ENDLESS_INTERVAL_FACTOR = 0.93  # el intervalo se multiplica por esto en cada nivel extra
MIN_SPAWN_INTERVAL = 0.08

QUOTA = QuotaDef(per_tier=7, tier_size=10, enemy_margin=1.4)

LEVEL_BREAK = LevelBreakDef(duration=1.5, magnet_speed=1400.0)

SCALING = ScalingDef(
    hp_per_level=0.12,
    damage_per_level=0.05,
    speed_per_level=0.02,
    speed_cap=290.0,  # por debajo del jugador (300)
)

BOSS_EVERY = 10  # niveles de jefe (game/bosses/boss_defs.py): no avanzan hasta matarlo

validate_table(WAVES)
require_positive("oleadas", MIN_SPAWN_INTERVAL=MIN_SPAWN_INTERVAL)
require(0 < ENDLESS_INTERVAL_FACTOR <= 1, "oleadas", "ENDLESS_INTERVAL_FACTOR fuera de (0, 1]")
require(BOSS_EVERY >= 2, "oleadas", "BOSS_EVERY debe ser >= 2")
