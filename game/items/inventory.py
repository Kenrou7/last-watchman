"""Inventario de consumibles de la partida: cantidades, el seleccionado y su uso. Sin dibujado."""

from collections.abc import Mapping

from game.items.consumable_defs import CONSUMABLE_DEFS, ConsumableDef
from game.items.consumable_effects import CONSUMABLE_EFFECTS, ConsumableContext, ConsumableEffect


class Inventory:
    def __init__(
        self,
        defs: Mapping[str, ConsumableDef] = CONSUMABLE_DEFS,
        effects: Mapping[str, ConsumableEffect] = CONSUMABLE_EFFECTS,
    ) -> None:
        self.defs = defs
        self.effects = effects
        self.kinds = tuple(defs)  # en el orden de Tab
        self.counts = dict.fromkeys(self.kinds, 0)
        self.selected = 0  # índice en `kinds`

    @property
    def selected_kind(self) -> str:
        return self.kinds[self.selected]

    def count(self, kind: str) -> int:
        return self.counts[kind]

    def full(self, kind: str) -> bool:
        return self.counts[kind] >= self.defs[kind].max_stack

    def add(self, kind: str, n: int = 1) -> int:
        """Suma hasta el máximo del tipo y devuelve lo que no entró."""
        room = self.defs[kind].max_stack - self.counts[kind]
        taken = max(0, min(n, room))
        self.counts[kind] += taken
        return n - taken

    def select(self, kind: str) -> None:
        self.selected = self.kinds.index(kind)

    def cycle(self) -> None:
        """Tab: pasa al siguiente en orden (también a los que están en 0: es predecible)."""
        self.selected = (self.selected + 1) % len(self.kinds)

    def use(self, ctx: ConsumableContext) -> bool:
        """Usa el seleccionado. Con 0, o si el efecto no se pudo aplicar, no gasta nada."""
        kind = self.selected_kind
        if self.counts[kind] <= 0:
            return False
        d = self.defs[kind]
        if not self.effects[d.effect](d.params, ctx):
            return False
        self.counts[kind] -= 1
        return True
