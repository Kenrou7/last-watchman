"""Habilidades activas y sus mejoras (datos de balance).

Cada habilidad tiene una recarga y un `effect` que elige la función que la
ejecuta (game/skill_effects.py → SKILL_EFFECTS, que valida que exista). Sus
números van en `params`, una dataclass propia de cada efecto. Para agregar una
habilidad: una entrada en SKILL_DEFS (y sus mejoras en SKILL_UPGRADE_DEFS); si
el efecto es nuevo, sus params y una función más en SKILL_EFFECTS.

Una mejora de habilidad suma `value` por nivel a un número de la habilidad
(`stat`: "cooldown" o un campo de sus params). Entra al pool de mejoras al subir
de nivel solo si el jugador tiene esa habilidad, y no pasa de `max_level`.
"""

from dataclasses import dataclass, fields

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

    def __post_init__(self) -> None:
        require_positive(f"habilidad {self.name!r}", cooldown=self.cooldown)


@dataclass(frozen=True)
class SkillUpgradeDef:
    skill: str
    name: str
    description: str  # formato con {value}
    stat: str  # "cooldown" o un campo de los params de la habilidad
    value: float  # lo que suma cada nivel (negativo para bajar la recarga)
    max_level: int

    def __post_init__(self) -> None:
        owner = f"mejora de habilidad {self.name!r}"
        require(self.value != 0, owner, "value no puede ser 0")
        require(self.max_level >= 1, owner, f"max_level debe ser >= 1 (es {self.max_level})")
        self.description.format(value=self.value)


SKILL_DEFS: dict[str, SkillDef] = {
    "coil": SkillDef(
        name="Bobina de descarga",
        description="Rayo en cadena que aturde",
        effect="chain_lightning",
        cooldown=8.0,
        params=CoilParams(damage=25, range=420.0, jump_radius=180.0, targets=4, stun=1.5),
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
    ),
    "bell": SkillDef(
        name="Campana del sereno",
        description="Onda que empuja a los que te rodean",
        effect="bell",
        cooldown=10.0,
        params=BellParams(damage=8, radius=220.0, knockback=220.0, knock_time=0.3),
    ),
}

SKILL_UPGRADE_DEFS: dict[str, SkillUpgradeDef] = {
    "coil_cooldown": SkillUpgradeDef(
        "coil", "Bobina: recarga", "Recarga {value:+.1f} s", "cooldown", -1.0, 4
    ),
    "coil_damage": SkillUpgradeDef(
        "coil", "Bobina: daño", "+{value:.0f} daño por salto", "damage", 8, 5
    ),
    "coil_targets": SkillUpgradeDef(
        "coil", "Bobina: saltos", "Salta a +{value:.0f} enemigo", "targets", 1, 4
    ),
    "mortar_cooldown": SkillUpgradeDef(
        "mortar", "Mortero: recarga", "Recarga {value:+.1f} s", "cooldown", -1.5, 4
    ),
    "mortar_damage": SkillUpgradeDef(
        "mortar", "Mortero: daño", "+{value:.0f} daño de la explosión", "damage", 12, 5
    ),
    "mortar_radius": SkillUpgradeDef(
        "mortar", "Mortero: radio", "+{value:.0f} px de explosión", "blast_radius", 20, 4
    ),
    "bell_cooldown": SkillUpgradeDef(
        "bell", "Campana: recarga", "Recarga {value:+.1f} s", "cooldown", -1.2, 4
    ),
    "bell_damage": SkillUpgradeDef("bell", "Campana: daño", "+{value:.0f} daño", "damage", 5, 5),
    "bell_radius": SkillUpgradeDef(
        "bell", "Campana: radio", "+{value:.0f} px de onda", "radius", 30, 4
    ),
}


def stat_value(d: SkillDef, stat: str) -> float:
    """El valor base de `stat` en la habilidad ("cooldown" o un campo de sus params)."""
    return d.cooldown if stat == "cooldown" else float(getattr(d.params, stat))


def validate_skill_upgrades(
    skills: dict[str, SkillDef], upgrades: dict[str, SkillUpgradeDef]
) -> None:
    """Cada mejora apunta a una habilidad y un número que existen, y al tope sigue siendo > 0."""
    for uid, u in upgrades.items():
        owner = f"mejora de habilidad {uid!r}"
        require_known(owner, "skill", u.skill, skills)
        d = skills[u.skill]
        types: dict[str, object] = {"cooldown": float} | {f.name: f.type for f in fields(d.params)}
        require_known(owner, "stat", u.stat, types)
        if types[u.stat] is int:
            require(float(u.value).is_integer(), owner, f"{u.stat} es entero: value también")
        final = stat_value(d, u.stat) + u.value * u.max_level
        require(final > 0, owner, f"en su tope {u.stat} queda en {final} (debe ser > 0)")


validate_skill_upgrades(SKILL_DEFS, SKILL_UPGRADE_DEFS)
