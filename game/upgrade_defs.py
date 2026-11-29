"""Mejoras que se ofrecen al subir de nivel (datos de balance).

`effect` elige cómo se aplica (ver game/upgrades.py → EFFECTS, que valida que
exista) y `value` es lo que suma cada nivel. Para agregar una mejora: una
entrada nueva acá; si el efecto es nuevo, una función más en EFFECTS.
"""

from dataclasses import dataclass

from game.validation import require, require_positive


@dataclass(frozen=True)
class UpgradeDef:
    name: str
    description: str
    effect: str
    value: float
    max_level: int

    def __post_init__(self) -> None:
        owner = f"mejora {self.name!r}"
        require_positive(owner, value=self.value)
        require(self.max_level >= 1, owner, f"max_level debe ser >= 1 (es {self.max_level})")


UPGRADE_DEFS: dict[str, UpgradeDef] = {
    "damage": UpgradeDef(
        name="Poder",
        description="+20% daño",
        effect="damage_mult",
        value=0.20,
        max_level=5,
    ),
    "fire_rate": UpgradeDef(
        name="Cadencia",
        description="+15% velocidad de disparo",
        effect="fire_rate_mult",
        value=0.15,
        max_level=5,
    ),
    "move_speed": UpgradeDef(
        name="Botas",
        description="+10% velocidad de movimiento",
        effect="move_speed_mult",
        value=0.10,
        max_level=5,
    ),
    "max_hp": UpgradeDef(
        name="Vitalidad",
        description="+20 vida máxima (y cura 20)",
        effect="max_hp",
        value=20,
        max_level=5,
    ),
    "pickup": UpgradeDef(
        name="Imán",
        description="+30% radio de recolección",
        effect="pickup_mult",
        value=0.30,
        max_level=5,
    ),
    "projectiles": UpgradeDef(
        name="Multidisparo",
        description="+1 proyectil por disparo",
        effect="extra_projectiles",
        value=1,
        max_level=5,
    ),
}
