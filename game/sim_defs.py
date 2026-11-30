"""Parámetros del bot de simulación y objetivos de dificultad (datos).

Los usa `scripts/simulate.py` (game/bot.py + game/simulation.py) para medir la
dificultad sin que nadie juegue. Los objetivos son provisorios: las cartas de
balance los van ajustando.
"""

from dataclasses import dataclass

from game.upgrade_defs import UPGRADE_DEFS
from game.validation import require, require_known, require_positive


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

    def __post_init__(self) -> None:
        owner = "bot"
        require_positive(
            owner,
            danger_radius=self.danger_radius,
            wall_margin=self.wall_margin,
            wall_weight=self.wall_weight,
            obstacle_margin=self.obstacle_margin,
        )
        for uid in self.upgrade_priority:
            require_known(owner, "mejora", uid, UPGRADE_DEFS)
        require(
            len(set(self.upgrade_priority)) == len(self.upgrade_priority),
            owner,
            "upgrade_priority con repetidos",
        )


@dataclass(frozen=True)
class DifficultyTargets:
    """Objetivos de dificultad, en segundos sobrevividos."""

    idle_max: float  # el bot quieto muere antes de esto
    skilled_median_min: float  # mediana del bot hábil entre min y max
    skilled_median_max: float
    skilled_never: float  # ninguna semilla del bot hábil llega a esto

    def __post_init__(self) -> None:
        owner = "objetivos de dificultad"
        require_positive(owner, idle_max=self.idle_max, skilled_never=self.skilled_never)
        require(
            0 < self.skilled_median_min <= self.skilled_median_max <= self.skilled_never,
            owner,
            "se espera 0 < skilled_median_min <= skilled_median_max <= skilled_never",
        )


SIM_DT = 1 / 30  # s por paso: fijo para que sea determinista (y el doble de rápido que 60 fps)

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

TARGETS = DifficultyTargets(
    idle_max=120.0,
    skilled_median_min=6 * 60.0,
    skilled_median_max=12 * 60.0,
    skilled_never=20 * 60.0,
)

require_positive("simulación", SIM_DT=SIM_DT)
