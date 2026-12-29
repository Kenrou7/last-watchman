"""Consumibles y cofres en `GameState`: inventario, drops, recolección y apertura. Sin dibujado.

La lógica está en game/items/ (inventory, drops, chests); acá se conecta con el jugador,
los obstáculos, las monedas y las recompensas de habilidad de la partida.
"""

from game.core.state_base import StateBase
from game.entities import entity_config
from game.entities.enemy import Enemy
from game.items import items_config
from game.items.chests import ChestSpawner, open_chest, touched
from game.items.consumable_effects import ConsumableContext
from game.items.drops import ConsumablePickup, collect_consumables, roll_consumable
from game.items.inventory import Inventory
from game.progression.upgrades import pickup_radius


class ItemsMixin(StateBase):
    def reset_items(self) -> None:
        """Partida nueva: inventario vacío, nada en el piso y ningún cofre."""
        self.inventory = Inventory()
        self.consumable_items = []
        self.chests = []
        self.chest_spawner = ChestSpawner()

    def use_consumable(self) -> bool:
        """Espacio: usa el consumible seleccionado. False si no hay, no se puede o no se juega."""
        if not self.in_play:
            return False
        ctx = ConsumableContext(self.player, self.enemies, self.boss, self.sees, self.skill_field)
        return self.inventory.use(ctx)

    def next_consumable(self) -> None:
        """Tab: selecciona el consumible siguiente."""
        if self.in_play:
            self.inventory.cycle()

    def drop_consumables(self, dead: list[Enemy], boss: Enemy | None) -> None:
        """Tira los consumibles de los enemigos que acaban de morir, menos el jefe.

        `boss` es el de antes de sacar a los muertos: al morir, la pelea ya terminó.
        """
        for e in dead:
            kind = None if e is boss else roll_consumable(bool(e.affixes), self.rng)
            if kind is not None:
                item = ConsumablePickup(e.x, e.y, 1, items_config.ITEM_RADIUS, kind)
                self.obstacles.settle([item])
                self.consumable_items.append(item)

    def _update_items(self, dt: float) -> None:
        """Un frame: cofres que aparecen, cofres que se abren y consumibles que se juntan."""
        p = self.player
        self.chest_spawner.update(dt, self.chests, (p.x, p.y), self.obstacles, self.rng)
        for chest in touched(self.chests, p.x, p.y, p.radius):
            self.chests.remove(chest)
            loot = open_chest(chest, self.rng, entity_config.COIN_RADIUS)
            self.obstacles.settle(loot.items)
            self.obstacles.settle(loot.coins)
            self.consumable_items.extend(loot.items)
            self.coins.extend(loot.coins)
            if loot.skill:
                self.skill_reward.queue()
        radius = pickup_radius(self.upgrades.mods)
        self.consumable_items = collect_consumables(
            self.consumable_items,
            self.inventory,
            p,
            radius,
            entity_config.GEM_ATTRACT_SPEED,
            dt,
        )
        self.obstacles.settle_buried(self.consumable_items)
