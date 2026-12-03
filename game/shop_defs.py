"""Mejoras permanentes de la tienda (datos de balance).

`effect` usa los mismos efectos que las mejoras de nivel (game/upgrades.py →
EFFECTS) y `value` es lo que suma cada nivel comprado. No hay nivel máximo:
cada nivel suma el valor completo y lo que frena es el costo, que crece
exponencialmente. El costo del nivel n (0 = primero) es
round(base_cost * cost_growth ** n).
"""

from dataclasses import dataclass

from game.validation import require, require_positive


@dataclass(frozen=True)
class ShopItemDef:
    name: str
    description: str
    effect: str
    value: float
    base_cost: int
    cost_growth: float

    def __post_init__(self) -> None:
        owner = f"mejora permanente {self.name!r}"
        require_positive(owner, value=self.value, base_cost=self.base_cost)
        require(self.cost_growth >= 1, owner, f"cost_growth debe ser >= 1 ({self.cost_growth})")


SHOP_DEFS: dict[str, ShopItemDef] = {
    "max_hp": ShopItemDef(
        name="Vida",
        description="+10 vida máxima",
        effect="max_hp",
        value=10,
        base_cost=10,
        cost_growth=1.5,
    ),
    "damage": ShopItemDef(
        name="Fuerza",
        description="+10% daño",
        effect="damage_mult",
        value=0.10,
        base_cost=15,
        cost_growth=1.6,
    ),
    "move_speed": ShopItemDef(
        name="Agilidad",
        description="+5% velocidad de movimiento",
        effect="move_speed_mult",
        value=0.05,
        base_cost=10,
        cost_growth=1.5,
    ),
    "pickup": ShopItemDef(
        name="Magnetismo",
        description="+15% radio de recolección",
        effect="pickup_mult",
        value=0.15,
        base_cost=8,
        cost_growth=1.5,
    ),
}
