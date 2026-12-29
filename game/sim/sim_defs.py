"""Parámetros del bot de simulación y objetivos de dificultad (datos).

Los usa `scripts/simulate.py` (game/sim/bot.py + game/sim/simulation.py) para medir la
dificultad sin que nadie juegue, en nivel de juego alcanzado. Los objetivos
son provisorios: las cartas de balance los van ajustando.
"""

from dataclasses import dataclass

from game.core.validation import require, require_known, require_positive
from game.items.consumable_defs import CONSUMABLE_DEFS
from game.progression.upgrade_defs import UPGRADE_DEFS


@dataclass(frozen=True)
class BotDef:
    """Cómo decide el bot hábil.

    danger_radius: px; los enemigos más cerca que esto empujan al bot.
    wall_margin:   px; dentro de esta distancia al borde, el borde empuja.
    wall_weight:   cuánto pesa el empuje del borde frente al de los enemigos.
    obstacle_margin: px; los muros más cerca que esto empujan (con wall_weight).
    upgrade_priority: orden fijo para elegir mejoras (la primera que aparezca
                      en la oferta). Las que no figuran van al final.
    """

    danger_radius: float
    wall_margin: float
    wall_weight: float
    obstacle_margin: float
    upgrade_priority: tuple[str, ...]
    skill_radius: float = 250.0  # px: el hábil usa una habilidad lista si hay
    skill_crowd: int = 6  # al menos esta cantidad de enemigos a menos de skill_radius
    tonic_below: float = 0.4  # fracción de vida por debajo de la cual toma un tónico
    crowd_items: tuple[str, ...] = (
        "flare",
        "holy_water",
        "oil",
    )  # consumibles con multitud, en orden

    def __post_init__(self) -> None:
        owner = "bot"
        require_positive(
            owner,
            skill_radius=self.skill_radius,
            skill_crowd=self.skill_crowd,
            danger_radius=self.danger_radius,
            wall_margin=self.wall_margin,
            wall_weight=self.wall_weight,
            obstacle_margin=self.obstacle_margin,
        )
        require(0 < self.tonic_below < 1, owner, f"tonic_below fuera de (0, 1): {self.tonic_below}")
        for kind in self.crowd_items:
            require_known(owner, "consumible", kind, CONSUMABLE_DEFS)
        for uid in self.upgrade_priority:
            require_known(owner, "mejora", uid, UPGRADE_DEFS)
        require(
            len(set(self.upgrade_priority)) == len(self.upgrade_priority),
            owner,
            "upgrade_priority con repetidos",
        )


@dataclass(frozen=True)
class DifficultyTargets:
    """Objetivos de dificultad, en nivel de juego alcanzado."""

    idle_max: int  # el bot quieto muere antes de llegar a este nivel
    skilled_median_min: int  # mediana del bot hábil entre min y max
    skilled_median_max: int
    skilled_never: int  # ninguna semilla del bot hábil llega a este nivel

    def __post_init__(self) -> None:
        owner = "objetivos de dificultad"
        require_positive(owner, idle_max=self.idle_max, skilled_never=self.skilled_never)
        require(
            0 < self.skilled_median_min <= self.skilled_median_max < self.skilled_never,
            owner,
            "se espera 0 < skilled_median_min <= skilled_median_max < skilled_never",
        )


SIM_DT = 1 / 30  # s por paso: fijo para que sea determinista (y el doble de rápido que 60 fps)

WATCH_SPEEDS = (1, 2, 4, 8)  # modo visual: pasos de SIM_DT por frame dibujado (teclas 1/2/4/8)
WATCH_PICK_SECONDS = 4.0  # modo visual: cuánto se muestra la última mejora elegida

BOT = BotDef(
    danger_radius=260.0,
    wall_margin=400.0,
    wall_weight=2.0,
    obstacle_margin=70.0,
    upgrade_priority=(
        "move_speed",
        "max_hp",
        "damage",
        "fire_rate",
        "projectiles",
        "armor",
        "regen",
        "pierce",
        "pickup",
    ),
)

SIM_MAX_TIME = 60 * 60.0  # s; tope de seguridad por si una partida no avanza ni termina

TARGETS = DifficultyTargets(
    idle_max=4,
    skilled_median_min=8,
    skilled_median_max=15,
    skilled_never=30,
)

require_positive("simulación", SIM_DT=SIM_DT, SIM_MAX_TIME=SIM_MAX_TIME)
require_positive("simulación", WATCH_PICK_SECONDS=WATCH_PICK_SECONDS)
require(
    bool(WATCH_SPEEDS) and all(s >= 1 for s in WATCH_SPEEDS),
    "simulación",
    "WATCH_SPEEDS: velocidades enteras >= 1",
)
