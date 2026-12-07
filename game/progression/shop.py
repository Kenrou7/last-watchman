"""Tienda de mejoras permanentes: costos, compra y aplicación. Sin dibujado."""

from collections.abc import Mapping

from game.core.save import SaveData
from game.core.validation import require_known
from game.entities.player import Player
from game.progression.shop_defs import SHOP_DEFS, ShopItemDef
from game.progression.upgrades import EFFECTS, Modifiers

ShopDefs = Mapping[str, ShopItemDef]


def validate_shop_effects(defs: ShopDefs) -> None:
    for item_id, d in defs.items():
        require_known(f"mejora permanente {item_id!r}", "effect", d.effect, EFFECTS)


validate_shop_effects(SHOP_DEFS)  # al importar: falla al arrancar


def level_of(data: SaveData, item_id: str) -> int:
    """Nivel comprado. Sin tope: un guardado con niveles altos se respeta tal cual."""
    return data.shop_levels.get(item_id, 0)


def next_cost(data: SaveData, item_id: str, defs: ShopDefs = SHOP_DEFS) -> int:
    """Costo del próximo nivel: crece con `cost_growth` para siempre."""
    d = defs[item_id]
    return round(d.base_cost * d.cost_growth ** level_of(data, item_id))


def can_buy(data: SaveData, item_id: str, defs: ShopDefs = SHOP_DEFS) -> bool:
    return data.coins >= next_cost(data, item_id, defs)


def buy(data: SaveData, item_id: str, defs: ShopDefs = SHOP_DEFS) -> bool:
    """Compra el próximo nivel. Devuelve False (sin cambios) si no alcanza."""
    cost = next_cost(data, item_id, defs)
    if data.coins < cost:
        return False
    data.coins -= cost
    data.shop_levels[item_id] = level_of(data, item_id) + 1
    return True


def apply_permanent(
    data: SaveData, player: Player, mods: Modifiers, defs: ShopDefs = SHOP_DEFS
) -> None:
    """Aplica las mejoras compradas al empezar una partida."""
    for item_id in defs:
        for _ in range(level_of(data, item_id)):
            apply_level(item_id, player, mods, defs)


def apply_level(item_id: str, player: Player, mods: Modifiers, defs: ShopDefs = SHOP_DEFS) -> None:
    """Un nivel de la mejora: al empezar la partida o al comprarlo en medio de ella."""
    d = defs[item_id]
    EFFECTS[d.effect](player, mods, d.value)
