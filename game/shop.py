"""Tienda de mejoras permanentes: costos, compra, aplicación y menú. Sin dibujado."""

from collections.abc import Mapping

from game.player import Player
from game.save import SaveData
from game.shop_defs import SHOP_DEFS, ShopItemDef
from game.upgrades import EFFECTS, Modifiers
from game.validation import require_known

ShopDefs = Mapping[str, ShopItemDef]


def validate_shop_effects(defs: ShopDefs) -> None:
    for item_id, d in defs.items():
        require_known(f"mejora permanente {item_id!r}", "effect", d.effect, EFFECTS)


validate_shop_effects(SHOP_DEFS)  # al importar: falla al arrancar


def level_of(data: SaveData, item_id: str, defs: ShopDefs = SHOP_DEFS) -> int:
    """Nivel comprado, acotado al máximo (un guardado viejo podría tener de más)."""
    return min(data.shop_levels.get(item_id, 0), defs[item_id].max_level)


def next_cost(data: SaveData, item_id: str, defs: ShopDefs = SHOP_DEFS) -> int | None:
    """Costo del próximo nivel, o None si ya está al máximo."""
    d = defs[item_id]
    level = level_of(data, item_id, defs)
    if level >= d.max_level:
        return None
    return round(d.base_cost * d.cost_growth**level)


def can_buy(data: SaveData, item_id: str, defs: ShopDefs = SHOP_DEFS) -> bool:
    cost = next_cost(data, item_id, defs)
    return cost is not None and data.coins >= cost


def buy(data: SaveData, item_id: str, defs: ShopDefs = SHOP_DEFS) -> bool:
    """Compra el próximo nivel. Devuelve False (sin cambios) si no alcanza o está al máximo."""
    cost = next_cost(data, item_id, defs)
    if cost is None or data.coins < cost:
        return False
    data.coins -= cost
    data.shop_levels[item_id] = level_of(data, item_id, defs) + 1
    return True


def apply_permanent(
    data: SaveData, player: Player, mods: Modifiers, defs: ShopDefs = SHOP_DEFS
) -> None:
    """Aplica las mejoras compradas al empezar una partida."""
    for item_id, d in defs.items():
        for _ in range(level_of(data, item_id, defs)):
            EFFECTS[d.effect](player, mods, d.value)


class ShopMenu:
    """Qué mejora está seleccionada en la pantalla de tienda."""

    def __init__(self, defs: ShopDefs = SHOP_DEFS) -> None:
        self.items = list(defs)
        self.open = False
        self.selected = 0

    def show(self) -> None:
        self.open, self.selected = True, 0

    def close(self) -> None:
        self.open = False

    def select(self, index: int) -> None:
        self.selected = index

    def move_selection(self, delta: int) -> None:
        self.selected = (self.selected + delta) % len(self.items)
