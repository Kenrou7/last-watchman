"""Mejoras que se ofrecen al subir de nivel (datos de balance).

`effect` elige cómo se aplica (ver game/upgrades.py → EFFECTS, que valida que
exista) y `value` es lo que suma cada nivel. Para agregar una mejora: una
entrada nueva acá; si el efecto es nuevo, una función más en EFFECTS.

Techos: `max_level` es blando (pasado ese nivel la mejora se sigue ofreciendo,
pero suma `value * SOFT_CAP_FACTOR`); `hard_max_level` es duro (no se ofrece
más). Sin techo duro (None) la mejora crece para siempre.

`description` es un formato con `{value}` (el valor del próximo nivel), así la
tarjeta muestra el valor reducido pasado el techo blando.
"""

from dataclasses import dataclass

from game.validation import require, require_positive, require_probability

SOFT_CAP_FACTOR = 0.5  # fracción del valor normal que suma cada nivel pasado max_level


@dataclass(frozen=True)
class UpgradeDef:
    name: str
    description: str
    effect: str
    value: float
    max_level: int
    hard_max_level: int | None = None

    def __post_init__(self) -> None:
        owner = f"mejora {self.name!r}"
        require_positive(owner, value=self.value)
        require(self.max_level >= 1, owner, f"max_level debe ser >= 1 (es {self.max_level})")
        require(
            self.hard_max_level is None or self.hard_max_level >= self.max_level,
            owner,
            f"hard_max_level ({self.hard_max_level}) debe ser >= max_level ({self.max_level})",
        )
        self.describe(self.value)  # el formato tiene que andar ya, no al mostrar la tarjeta

    def value_at(self, level: int) -> float:
        """Lo que suma el nivel `level` (1 = el primero)."""
        return self.value if level <= self.max_level else self.value * SOFT_CAP_FACTOR

    def total_at(self, level: int) -> float:
        """Lo que suman en total los niveles 1..`level`."""
        return sum(self.value_at(n) for n in range(1, level + 1))

    def describe(self, value: float) -> str:
        return self.description.format(value=value)


@dataclass(frozen=True)
class FillerDef:
    """Opción de relleno: se ofrece cuando no alcanzan las mejoras disponibles."""

    name: str
    description: str
    heal: int = 0
    coins: int = 0

    def __post_init__(self) -> None:
        owner = f"relleno {self.name!r}"
        require(self.heal >= 0 and self.coins >= 0, owner, "heal y coins deben ser >= 0")
        require(self.heal + self.coins > 0, owner, "tiene que dar algo (heal o coins)")


UPGRADE_DEFS: dict[str, UpgradeDef] = {
    "damage": UpgradeDef(
        name="Poder",
        description="+{value:.0%} daño",
        effect="damage_mult",
        value=0.20,
        max_level=5,
    ),
    "fire_rate": UpgradeDef(
        name="Cadencia",
        description="+{value:.0%} velocidad de disparo",
        effect="fire_rate_mult",
        value=0.15,
        max_level=5,
        hard_max_level=15,  # más cadencia = más proyectiles por segundo
    ),
    "move_speed": UpgradeDef(
        name="Botas",
        description="+{value:.0%} velocidad de movimiento",
        effect="move_speed_mult",
        value=0.10,
        max_level=5,
        hard_max_level=10,
    ),
    "max_hp": UpgradeDef(
        name="Vitalidad",
        description="+{value:.0f} vida máxima (y cura {value:.0f})",
        effect="max_hp",
        value=20,
        max_level=5,
    ),
    "pickup": UpgradeDef(
        name="Imán",
        description="+{value:.0%} radio de recolección",
        effect="pickup_mult",
        value=0.30,
        max_level=5,
        hard_max_level=10,
    ),
    "projectiles": UpgradeDef(
        name="Multidisparo",
        description="+{value:.0f} proyectil por disparo",
        effect="extra_projectiles",
        value=1,
        max_level=5,
        hard_max_level=5,  # entero: no tiene valor reducido; y cuida el tope de proyectiles
    ),
    "regen": UpgradeDef(
        name="Regeneración",
        description="Cura {value:.2g} de vida por segundo",
        effect="regen",
        value=0.5,
        max_level=5,
        hard_max_level=10,
    ),
    "armor": UpgradeDef(
        name="Armadura",
        description="-{value:.0%} daño recibido",
        effect="armor",
        value=0.08,
        max_level=5,
        hard_max_level=8,  # tope de reducción: 52%
    ),
    "pierce": UpgradeDef(
        name="Perforación",
        description="El proyectil atraviesa +{value:.0f} enemigo",
        effect="pierce",
        value=1,
        max_level=3,
        hard_max_level=3,  # entero: no tiene valor reducido
    ),
}

FILLER_DEFS: dict[str, FillerDef] = {
    "rest": FillerDef(name="Respiro", description="Cura 30 de vida", heal=30),
    "purse": FillerDef(name="Bolsa", description="+5 monedas", coins=5),
}

MAX_ARMOR = UPGRADE_DEFS["armor"].total_at(UPGRADE_DEFS["armor"].hard_max_level or 0)
require_probability("mejora 'armor'", "reducción máxima", MAX_ARMOR)
require(MAX_ARMOR < 1, "mejora 'armor'", "la armadura no puede anular todo el daño")
require(not set(FILLER_DEFS) & set(UPGRADE_DEFS), "rellenos", "un id repite el de una mejora")
