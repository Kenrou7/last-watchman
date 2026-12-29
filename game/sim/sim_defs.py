"""Parámetros del bot de simulación y objetivos de dificultad (datos).

Los usa `scripts/simulate.py` (game/sim/bot.py + game/sim/simulation.py) para medir la
dificultad sin que nadie juegue, en nivel de juego alcanzado. Los objetivos
son provisorios: las cartas de balance los van ajustando.
"""

from dataclasses import dataclass

from game.core.validation import require, require_known, require_positive
from game.items.consumable_defs import CONSUMABLE_DEFS
from game.progression.shop_defs import SHOP_DEFS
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
    shop_priority: desempate de la tienda entre intentos (ver `SkilledBot.shop`): ante
                   el mismo costo, compra primero la que figura antes.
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
    shop_priority: tuple[str, ...] = ("max_hp", "damage", "move_speed", "pickup")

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
        for item in self.shop_priority:
            require_known(owner, "ítem de la tienda", item, SHOP_DEFS)
        require(
            len(set(self.shop_priority)) == len(self.shop_priority),
            owner,
            "shop_priority con repetidos",
        )


@dataclass(frozen=True)
class DifficultyTargets:
    """Objetivos de dificultad, en nivel de juego alcanzado.

    idle_max:        el bot quieto muere antes de llegar a este nivel.
    first_boss:      nivel del primer jefe que se mide.
    first_try_min/max: fracción de semillas en que el hábil vence a `first_boss` en su
                     primer intento (llega a un nivel mayor), entre min y max.
    chain_level:     encadenando intentos, el hábil vence cada jefe hasta este nivel
                     (inclusive) en `chain_max_tries` intentos o menos, en cada semilla.
    final_min_tries: el jefe de `chain_level` necesita al menos tantos intentos en la
                     mayoría (más de la mitad) de las semillas.
    """

    idle_max: int
    first_boss: int
    first_try_min: float
    first_try_max: float
    chain_level: int
    chain_max_tries: int
    final_min_tries: int

    def __post_init__(self) -> None:
        owner = "objetivos de dificultad"
        require_positive(
            owner,
            idle_max=self.idle_max,
            first_boss=self.first_boss,
            chain_level=self.chain_level,
            chain_max_tries=self.chain_max_tries,
            final_min_tries=self.final_min_tries,
        )
        require(
            0 <= self.first_try_min <= self.first_try_max <= 1,
            owner,
            "se espera 0 <= first_try_min <= first_try_max <= 1",
        )
        require(
            self.first_boss <= self.chain_level,
            owner,
            "se espera first_boss <= chain_level",
        )
        require(
            self.final_min_tries <= self.chain_max_tries,
            owner,
            "se espera final_min_tries <= chain_max_tries",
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
    first_boss=10,
    first_try_min=0.3,
    first_try_max=0.7,
    chain_level=50,
    chain_max_tries=5,
    final_min_tries=2,
)

require_positive("simulación", SIM_DT=SIM_DT, SIM_MAX_TIME=SIM_MAX_TIME)
require_positive("simulación", WATCH_PICK_SECONDS=WATCH_PICK_SECONDS)
require(
    bool(WATCH_SPEEDS) and all(s >= 1 for s in WATCH_SPEEDS),
    "simulación",
    "WATCH_SPEEDS: velocidades enteras >= 1",
)
