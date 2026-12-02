"""Habilidades activas y cómo crecen con su nivel (datos de balance).

Cada habilidad tiene una recarga y un `effect` que elige la función que la
ejecuta (game/skill_effects.py → SKILL_EFFECTS, que valida que exista). Sus
números van en `params`, una dataclass propia de cada efecto. Para agregar una
habilidad: una entrada en SKILL_DEFS; si el efecto es nuevo, sus params y una
función más en SKILL_EFFECTS. Cada una ocupa su propio espacio, con su tecla
(Q, W, E, R), en el orden de SKILL_DEFS.

Nivel de habilidad: arranca en 1 y sube cada SKILL_LEVEL_EVERY niveles de
jugador (el jugador elige cuál) o como recompensa de un jefe. Sin tope. Cada
nivel por encima del 1 suma SKILL_LEVEL_DAMAGE (fracción del valor base) a los
números de daño (`damage_stats`) y lo de `per_level` a los demás.
"""

from collections.abc import Mapping
from dataclasses import dataclass, field, fields, replace

from game.validation import require, require_known, require_positive


@dataclass(frozen=True)
class CoilParams:
    """Bobina de descarga: rayo al más cercano que salta en cadena y aturde."""

    damage: float
    range: float  # px hasta el primer objetivo
    jump_radius: float  # px entre un objetivo y el siguiente
    targets: int  # enemigos que toca como máximo (el primero incluido)
    stun: float  # s aturdidos

    def __post_init__(self) -> None:
        require_positive(
            "bobina",
            damage=self.damage,
            range=self.range,
            jump_radius=self.jump_radius,
            targets=self.targets,
            stun=self.stun,
        )


@dataclass(frozen=True)
class MortarParams:
    """Mortero de aceite: frasco en parábola a la zona más densa; explota y deja fuego."""

    damage: float
    min_range: float  # px: franja donde busca la masa de enemigos
    max_range: float
    blast_radius: float
    flight_time: float  # s en el aire (no choca con nada en vuelo)
    arc_height: float  # px de altura máxima (solo se dibuja)
    fire_dps: float  # daño por segundo del charco de fuego
    fire_radius: float
    fire_time: float  # s que dura el charco
    fire_tick: float  # s entre golpes del charco

    def __post_init__(self) -> None:
        owner = "mortero"
        require_positive(
            owner,
            damage=self.damage,
            min_range=self.min_range,
            blast_radius=self.blast_radius,
            flight_time=self.flight_time,
            arc_height=self.arc_height,
            fire_dps=self.fire_dps,
            fire_radius=self.fire_radius,
            fire_time=self.fire_time,
            fire_tick=self.fire_tick,
        )
        require(self.max_range > self.min_range, owner, "max_range debe ser > min_range")


@dataclass(frozen=True)
class BellParams:
    """Campana del sereno: onda alrededor del jugador que empuja y hace poco daño."""

    damage: float
    radius: float
    knockback: float  # px que retrocede cada enemigo
    knock_time: float  # s que dura el retroceso

    def __post_init__(self) -> None:
        require_positive(
            "campana",
            damage=self.damage,
            radius=self.radius,
            knockback=self.knockback,
            knock_time=self.knock_time,
        )


SkillParams = CoilParams | MortarParams | BellParams


@dataclass(frozen=True)
class SkillDef:
    name: str
    description: str
    effect: str
    cooldown: float  # s
    params: SkillParams
    damage_stats: tuple[str, ...]  # campos de params que crecen con SKILL_LEVEL_DAMAGE
    per_level: Mapping[str, float] = field(default_factory=dict)  # campo → suma por nivel
    level_text: str = ""  # qué gana por nivel además del daño, con {campo} de per_level

    def __post_init__(self) -> None:
        owner = f"habilidad {self.name!r}"
        require_positive(owner, cooldown=self.cooldown)
        types = {f.name: f.type for f in fields(self.params)}
        require(bool(self.damage_stats), owner, "damage_stats no puede estar vacío")
        for stat in (*self.damage_stats, *self.per_level):
            require_known(owner, "stat", stat, types)
        for stat, value in self.per_level.items():
            require(value > 0, owner, f"per_level.{stat} debe ser > 0")
            if types[stat] is int:
                require(float(value).is_integer(), owner, f"{stat} es entero: per_level también")
        self.level_text.format(**self.per_level)  # falla al cargar si nombra otro campo


SKILL_LEVEL_EVERY = 5  # niveles de jugador entre subidas de habilidad (5, 10, 15…)
SKILL_LEVEL_DAMAGE = 0.25  # +25 % del daño base por nivel de habilidad sobre el 1
STARTING_SKILL = "coil"  # con la que arranca toda partida

SKILL_DEFS: dict[str, SkillDef] = {
    "coil": SkillDef(
        name="Bobina de descarga",
        description="Rayo en cadena que aturde",
        effect="chain_lightning",
        cooldown=8.0,
        params=CoilParams(damage=25, range=420.0, jump_radius=180.0, targets=4, stun=1.5),
        damage_stats=("damage",),
        per_level={"targets": 1},
        level_text="salta a {targets:.0f} enemigo más",
    ),
    "mortar": SkillDef(
        name="Mortero de aceite",
        description="Frasco a la masa de enemigos: explota y deja fuego",
        effect="mortar",
        cooldown=12.0,
        params=MortarParams(
            damage=40,
            min_range=250.0,
            max_range=600.0,
            blast_radius=110.0,
            flight_time=0.9,
            arc_height=160.0,
            fire_dps=20.0,
            fire_radius=90.0,
            fire_time=4.0,
            fire_tick=0.5,
        ),
        damage_stats=("damage", "fire_dps"),
        per_level={"blast_radius": 10.0, "fire_radius": 8.0},
        level_text="+{blast_radius:.0f} px explosión, +{fire_radius:.0f} fuego",
    ),
    "bell": SkillDef(
        name="Campana del sereno",
        description="Onda que empuja a los que te rodean",
        effect="bell",
        cooldown=10.0,
        params=BellParams(damage=8, radius=220.0, knockback=220.0, knock_time=0.3),
        damage_stats=("damage",),
        per_level={"knockback": 20.0, "radius": 12.0},
        level_text="+{knockback:.0f} empuje, +{radius:.0f} px onda",
    ),
}


def params_at(d: SkillDef, level: int, damage_step: float = SKILL_LEVEL_DAMAGE) -> SkillParams:
    """Los params de la habilidad en `level` (1 = los de la definición)."""
    require(level >= 1, f"habilidad {d.name!r}", f"nivel {level} (debe ser >= 1)")
    extra = level - 1
    types = {f.name: f.type for f in fields(d.params)}
    values: dict[str, float] = {}
    for stat in d.damage_stats:
        values[stat] = float(getattr(d.params, stat)) * (1 + damage_step * extra)
    for stat, step in d.per_level.items():
        values[stat] = float(getattr(d.params, stat)) + step * extra
    for stat, v in values.items():
        if types[stat] is int:
            values[stat] = round(v)
    return replace(d.params, **values)  # type: ignore[arg-type]  # campos validados en SkillDef


def level_damage_gain(level: int, damage_step: float = SKILL_LEVEL_DAMAGE) -> float:
    """Cuánto sube el daño (fracción del actual) al pasar de `level` a `level + 1`."""
    return damage_step / (1 + damage_step * (level - 1))


require(SKILL_LEVEL_EVERY >= 1, "habilidades", "SKILL_LEVEL_EVERY debe ser >= 1")
require(SKILL_LEVEL_DAMAGE >= 0, "habilidades", "SKILL_LEVEL_DAMAGE debe ser >= 0")
require_known("habilidades", "STARTING_SKILL", STARTING_SKILL, SKILL_DEFS)
