"""Tabla de oleadas (datos de balance).

Cada fila rige desde `start` (s) hasta la siguiente:
  spawn_interval: s entre apariciones
  hp_mult:        multiplicador de vida de los enemigos que aparecen
  weights:        probabilidad relativa de cada tipo (claves de ENEMY_DEFS)

Después de la última fila la dificultad sigue creciendo cada ENDLESS_STEP
segundos (modo infinito).
"""

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from types import MappingProxyType

from game.enemy_defs import ENEMY_DEFS
from game.validation import (
    require,
    require_known,
    require_non_negative,
    require_positive,
)


@dataclass(frozen=True)
class WaveDef:
    start: float
    spawn_interval: float
    hp_mult: float
    weights: Mapping[str, float]

    def __post_init__(self) -> None:
        owner = f"oleada start={self.start}"
        require_non_negative(owner, start=self.start)
        require_positive(owner, spawn_interval=self.spawn_interval, hp_mult=self.hp_mult)
        require(bool(self.weights), owner, "weights vacío")
        for kind, weight in self.weights.items():
            require_known(owner, "tipo de enemigo", kind, ENEMY_DEFS)
            require_positive(owner, **{f"weights[{kind}]": weight})
        # Inmutable como el resto de la definición.
        object.__setattr__(self, "weights", MappingProxyType(dict(self.weights)))


def validate_table(waves: Sequence[WaveDef]) -> None:
    """La tabla arranca en 0 y está ordenada por `start`."""
    require(bool(waves), "oleadas", "tabla vacía")
    require(waves[0].start == 0, "oleadas", "la primera fila debe empezar en 0")
    starts = [w.start for w in waves]
    require(starts == sorted(set(starts)), "oleadas", f"starts no crecientes: {starts}")


WAVES: list[WaveDef] = [
    WaveDef(start=0, spawn_interval=1.5, hp_mult=1.0, weights={"basic": 1}),
    WaveDef(
        start=60, spawn_interval=1.0, hp_mult=1.2, weights={"basic": 3, "fast": 1, "archer": 0.4}
    ),
    WaveDef(
        start=120,
        spawn_interval=0.6,
        hp_mult=1.5,
        weights={"basic": 3, "fast": 2, "tank": 1, "archer": 0.8, "wolf": 0.8},
    ),
    WaveDef(
        start=180,
        spawn_interval=0.4,
        hp_mult=1.8,
        weights={"basic": 2, "fast": 2, "tank": 1, "archer": 1, "wolf": 1},
    ),
    WaveDef(
        start=240,
        spawn_interval=0.3,
        hp_mult=2.2,
        weights={"basic": 2, "fast": 2, "tank": 2, "archer": 1.2, "wolf": 1.2},
    ),
]

ENDLESS_STEP = 60.0  # s entre aumentos después de la última fila
ENDLESS_INTERVAL_FACTOR = 0.85  # el intervalo se multiplica por esto en cada paso
ENDLESS_HP_INCREMENT = 0.4  # se suma al hp_mult en cada paso
MIN_SPAWN_INTERVAL = 0.08

BOSS_ID = "boss"
BOSS_TIME = 300.0  # 5:00

validate_table(WAVES)
require_positive(
    "oleadas", ENDLESS_STEP=ENDLESS_STEP, MIN_SPAWN_INTERVAL=MIN_SPAWN_INTERVAL, BOSS_TIME=BOSS_TIME
)
require(0 < ENDLESS_INTERVAL_FACTOR <= 1, "oleadas", "ENDLESS_INTERVAL_FACTOR fuera de (0, 1]")
require_non_negative("oleadas", ENDLESS_HP_INCREMENT=ENDLESS_HP_INCREMENT)
require(ENEMY_DEFS[BOSS_ID].is_boss, "oleadas", f"BOSS_ID {BOSS_ID!r} no es un jefe")
