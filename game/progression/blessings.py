"""Bendiciones del farol: elegir 1 de 3 cada N jefes, duran toda la partida. Sin dibujado.

Las definiciones están en game/progression/blessing_defs.py. Mientras hay oferta el juego
está pausado, como al subir de nivel; la elección se muestra con las mismas
tarjetas que las mejoras.
"""

import random
from collections.abc import Callable, Mapping, Sequence

from game.core.validation import require, require_known
from game.entities.player import Player
from game.i18n import require_formats, require_keys, t
from game.progression.blessing_defs import BLESSING_CHOICES, BLESSING_DEFS, BlessingDef
from game.progression.upgrades import EFFECTS, CardText, Modifiers

BlessingDefs = Mapping[str, BlessingDef]


def _damage_taken(player: Player, mods: Modifiers, v: float) -> None:
    player.damage_taken *= 1 - v


BLESSING_EFFECTS: dict[str, Callable[[Player, Modifiers, float], None]] = {
    **EFFECTS,
    "damage_taken": _damage_taken,
}


def validate_blessings(defs: BlessingDefs) -> None:
    require(len(defs) >= BLESSING_CHOICES, "bendiciones", "menos que BLESSING_CHOICES")
    for bid, d in defs.items():
        owner = f"bendición {bid!r}"
        require_known(owner, "effect", d.effect, BLESSING_EFFECTS)
        require(d.effect != "damage_taken" or d.value < 1, owner, "damage_taken tiene que ser < 1")
        require_keys(owner, (f"blessing.{bid}.name",))
        require_formats(f"blessing.{bid}.desc", percent=d.percent, value=d.value)


validate_blessings(BLESSING_DEFS)  # al importar: falla al arrancar, no al elegir


class Blessings:
    def __init__(
        self,
        rng: random.Random,
        choices: int = BLESSING_CHOICES,
        defs: BlessingDefs = BLESSING_DEFS,
    ) -> None:
        self.rng = rng
        self.choices = choices
        self.defs = defs
        self.owned: list[str] = []  # en el orden en que se eligieron (se repiten)
        self.pending = 0  # bendiciones ganadas que todavía no se eligieron
        self.offer: list[str] | None = None
        self.selected = 0

    @property
    def choosing(self) -> bool:
        return self.offer is not None

    def queue(self) -> None:
        self.pending += 1

    def next_offer(self) -> None:
        """Si hay bendiciones pendientes, sortea las opciones de la próxima."""
        if self.offer is None and self.pending > 0:
            self.offer = self.rng.sample(list(self.defs), min(self.choices, len(self.defs)))
            self.selected = 0

    def select(self, index: int) -> None:
        self.selected = index

    def move_selection(self, delta: int) -> None:
        if self.offer:
            self.selected = (self.selected + delta) % len(self.offer)

    def choose(self, index: int, player: Player, mods: Modifiers) -> None:
        if self.offer is None:
            raise RuntimeError("No hay bendición para elegir")
        if not 0 <= index < len(self.offer):
            return
        self.grant(self.offer[index], player, mods)
        self.offer = None
        self.pending -= 1
        self.next_offer()

    def grant(self, bid: str, player: Player, mods: Modifiers) -> None:
        d = self.defs[bid]
        BLESSING_EFFECTS[d.effect](player, mods, d.value)
        self.owned.append(bid)

    def restore(self, owned: Sequence[str], player: Player, mods: Modifiers) -> None:
        """Al continuar: vuelve a aplicar las bendiciones que tenía la partida."""
        for bid in owned:
            self.grant(bid, player, mods)

    def card(self, bid: str) -> CardText:
        d = self.defs[bid]
        count = self.owned.count(bid)
        level = t("blessing.card_owned", count=count) if count else t("blessing.card")
        desc = t(f"blessing.{bid}.desc", percent=d.percent, value=d.value)
        return CardText(t(f"blessing.{bid}.name"), desc, level)
