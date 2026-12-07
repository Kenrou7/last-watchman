"""Mejoras permanentes de la tienda (datos de balance).

`effect` usa los mismos efectos que las mejoras de nivel (game/progression/upgrades.py →
EFFECTS) y `value` es lo que suma cada nivel comprado. No hay nivel máximo:
cada nivel suma el valor completo y lo que frena es el costo, que crece
exponencialmente. El costo del nivel n (0 = primero) es
round(base_cost * cost_growth ** n).

Nombre y descripción de cada id están en game/i18n (`shop.<id>.name` y `.desc`,
un formato con `{value}`).
"""

from dataclasses import dataclass

from game.core.validation import require, require_positive
from game.i18n import require_formats, require_keys


@dataclass(frozen=True)
class ShopItemDef:
    effect: str
    value: float
    base_cost: int
    cost_growth: float

    def __post_init__(self) -> None:
        owner = f"mejora permanente de {self.effect!r}"
        require_positive(owner, value=self.value, base_cost=self.base_cost)
        require(self.cost_growth >= 1, owner, f"cost_growth debe ser >= 1 ({self.cost_growth})")


SHOP_DEFS: dict[str, ShopItemDef] = {
    "max_hp": ShopItemDef(
        effect="max_hp",
        value=10,
        base_cost=10,
        cost_growth=1.5,
    ),
    "damage": ShopItemDef(
        effect="damage_mult",
        value=0.10,
        base_cost=15,
        cost_growth=1.6,
    ),
    "move_speed": ShopItemDef(
        effect="move_speed_mult",
        value=0.05,
        base_cost=10,
        cost_growth=1.5,
    ),
    "pickup": ShopItemDef(
        effect="pickup_mult",
        value=0.15,
        base_cost=8,
        cost_growth=1.5,
    ),
}


def _validate_texts() -> None:
    for item_id, d in SHOP_DEFS.items():
        require_keys(f"mejora permanente {item_id!r}", (f"shop.{item_id}.name",))
        require_formats(f"shop.{item_id}.desc", value=d.value)


_validate_texts()  # al importar: un texto faltante falla al arrancar
