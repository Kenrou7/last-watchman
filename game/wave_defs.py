"""Tabla de oleadas (datos de balance).

Cada fila rige desde `start` (s) hasta la siguiente:
  spawn_interval: s entre apariciones
  hp_mult:        multiplicador de vida de los enemigos que aparecen
  weights:        probabilidad relativa de cada tipo (claves de ENEMY_DEFS)

Después de la última fila la dificultad sigue creciendo cada ENDLESS_STEP
segundos (modo infinito).
"""

WAVES: list[dict] = [
    {"start": 0, "spawn_interval": 1.5, "hp_mult": 1.0, "weights": {"basic": 1}},
    {"start": 60, "spawn_interval": 1.0, "hp_mult": 1.2, "weights": {"basic": 3, "fast": 1}},
    {
        "start": 120,
        "spawn_interval": 0.7,
        "hp_mult": 1.5,
        "weights": {"basic": 3, "fast": 2, "tank": 1},
    },
    {
        "start": 180,
        "spawn_interval": 0.5,
        "hp_mult": 1.8,
        "weights": {"basic": 2, "fast": 2, "tank": 1},
    },
    {
        "start": 240,
        "spawn_interval": 0.4,
        "hp_mult": 2.2,
        "weights": {"basic": 2, "fast": 2, "tank": 2},
    },
]

ENDLESS_STEP = 60.0  # s entre aumentos después de la última fila
ENDLESS_INTERVAL_FACTOR = 0.85  # el intervalo se multiplica por esto en cada paso
ENDLESS_HP_INCREMENT = 0.4  # se suma al hp_mult en cada paso
MIN_SPAWN_INTERVAL = 0.08

BOSS_ID = "boss"
BOSS_TIME = 300.0  # 5:00
