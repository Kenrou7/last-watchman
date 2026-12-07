"""Mejoras que se ofrecen al subir de nivel (datos de balance).

`effect` elige cómo se aplica (ver game/progression/upgrades.py → EFFECTS, que valida que
exista) y `value` es lo que suma cada nivel. Para agregar una mejora: una
entrada nueva acá; si el efecto es nuevo, una función más en EFFECTS.

Techos: `max_level` es blando (pasado ese nivel la mejora se sigue ofreciendo,
pero suma `value * SOFT_CAP_FACTOR`); `hard_max_level` es duro (no se ofrece
más). Sin techo duro (None) la mejora crece para siempre.

Nombre y descripción de cada id están en game/i18n (`upgrade.<id>.name` y
`.desc`, `filler.<id>.…`). La descripción es un formato con `{value}` (el valor
del próximo nivel), así la tarjeta muestra el valor reducido pasado el techo blando.
"""

from dataclasses import dataclass

from game.core.validation import require, require_positive, require_probability
from game.i18n import require_formats, require_keys

SOFT_CAP_FACTOR = 0.5  # fracción del valor normal que suma cada nivel pasado max_level


@dataclass(frozen=True)
class UpgradeDef:
    effect: str
    value: float
    max_level: int
    hard_max_level: int | None = None

    def __post_init__(self) -> None:
        owner = f"mejora de {self.effect!r}"
        require_positive(owner, value=self.value)
        require(self.max_level >= 1, owner, f"max_level debe ser >= 1 (es {self.max_level})")
        require(
            self.hard_max_level is None or self.hard_max_level >= self.max_level,
            owner,
            f"hard_max_level ({self.hard_max_level}) debe ser >= max_level ({self.max_level})",
        )

    def value_at(self, level: int) -> float:
        """Lo que suma el nivel `level` (1 = el primero)."""
        return self.value if level <= self.max_level else self.value * SOFT_CAP_FACTOR

    def total_at(self, level: int) -> float:
        """Lo que suman en total los niveles 1..`level`."""
        return sum(self.value_at(n) for n in range(1, level + 1))


@dataclass(frozen=True)
class FillerDef:
    """Opción de relleno: se ofrece cuando no alcanzan las mejoras disponibles."""

    heal: int = 0
    coins: int = 0

    def __post_init__(self) -> None:
        owner = f"relleno (heal={self.heal}, coins={self.coins})"
        require(self.heal >= 0 and self.coins >= 0, owner, "heal y coins deben ser >= 0")
        require(self.heal + self.coins > 0, owner, "tiene que dar algo (heal o coins)")


UPGRADE_DEFS: dict[str, UpgradeDef] = {
    "damage": UpgradeDef(
        effect="damage_mult",
        value=0.20,
        max_level=5,
    ),
    "fire_rate": UpgradeDef(
        effect="fire_rate_mult",
        value=0.15,
        max_level=5,
        hard_max_level=15,  # más cadencia = más proyectiles por segundo
    ),
    "move_speed": UpgradeDef(
        effect="move_speed_mult",
        value=0.10,
        max_level=5,
        hard_max_level=10,
    ),
    "max_hp": UpgradeDef(
        effect="max_hp",
        value=20,
        max_level=5,
    ),
    "pickup": UpgradeDef(
        effect="pickup_mult",
        value=0.30,
        max_level=5,
        hard_max_level=10,
    ),
    "projectiles": UpgradeDef(
        effect="extra_projectiles",
        value=1,
        max_level=5,
        hard_max_level=5,  # entero: no tiene valor reducido; y cuida el tope de proyectiles
    ),
    "regen": UpgradeDef(
        effect="regen",
        value=0.5,
        max_level=5,
        hard_max_level=10,
    ),
    "armor": UpgradeDef(
        effect="armor",
        value=0.08,
        max_level=5,
        hard_max_level=8,  # tope de reducción: 52%
    ),
    "pierce": UpgradeDef(
        effect="pierce",
        value=1,
        max_level=3,
        hard_max_level=3,  # entero: no tiene valor reducido
    ),
}

FILLER_DEFS: dict[str, FillerDef] = {
    "rest": FillerDef(heal=30),
    "purse": FillerDef(coins=5),
}

MAX_ARMOR = UPGRADE_DEFS["armor"].total_at(UPGRADE_DEFS["armor"].hard_max_level or 0)
require_probability("mejora 'armor'", "reducción máxima", MAX_ARMOR)
require(MAX_ARMOR < 1, "mejora 'armor'", "la armadura no puede anular todo el daño")
require(not set(FILLER_DEFS) & set(UPGRADE_DEFS), "rellenos", "un id repite el de una mejora")


def _validate_texts() -> None:
    """Cada mejora y relleno tiene nombre y descripción en todos los idiomas, y formatean."""
    for uid, d in UPGRADE_DEFS.items():
        require_keys(f"mejora {uid!r}", (f"upgrade.{uid}.name",))
        require_formats(f"upgrade.{uid}.desc", value=d.value)
    for fid, f in FILLER_DEFS.items():
        require_keys(f"relleno {fid!r}", (f"filler.{fid}.name",))
        require_formats(f"filler.{fid}.desc", heal=f.heal, coins=f.coins)


_validate_texts()  # al importar: un texto faltante falla al arrancar
