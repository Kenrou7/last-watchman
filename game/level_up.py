"""Elección de mejoras al subir de nivel: cola de elecciones y oferta en pantalla.

Mientras haya una oferta (`choosing`) el juego está pausado. Sin dibujado.
"""

import random
from typing import Protocol

from game import config
from game.player import Player
from game.upgrade_defs import FILLER_DEFS, UPGRADE_DEFS
from game.upgrades import (
    CardText,
    FillerDefs,
    Modifiers,
    UpgradeDefs,
    apply_filler,
    apply_upgrade,
    card_text,
    roll_offer,
)


class ExtraUpgrades(Protocol):
    """Mejoras que se suman al pool según lo que tenga el jugador (las de habilidad)."""

    def upgrade_options(self) -> list[str]: ...

    def handles(self, uid: str) -> bool: ...

    def apply_upgrade(self, uid: str) -> None: ...

    def card(self, uid: str) -> CardText: ...


class LevelUpChoices:
    def __init__(
        self,
        rng: random.Random,
        defs: UpgradeDefs = UPGRADE_DEFS,
        fillers: FillerDefs = FILLER_DEFS,
        extra: ExtraUpgrades | None = None,
    ) -> None:
        self.rng = rng
        self.defs = defs
        self.fillers = fillers
        self.extra = extra
        self.mods = Modifiers()
        self.levels: dict[str, int] = {}
        self.pending = 0  # subidas de nivel que todavía no eligieron mejora
        self.offer: list[str] | None = None  # mejoras en pantalla
        self.selected = 0

    @property
    def choosing(self) -> bool:
        return self.offer is not None

    def queue(self, level: int) -> None:
        """Listener de Experience.on_level_up."""
        self.pending += 1

    def next_offer(self) -> None:
        """Si hay elecciones pendientes, sortea la próxima oferta."""
        while self.pending > 0:
            extra = self.extra.upgrade_options() if self.extra is not None else ()
            offer = roll_offer(
                self.rng, self.levels, config.UPGRADE_CHOICES, self.defs, self.fillers, extra
            )
            if offer:
                self.offer, self.selected = offer, 0
                return
            self.pending -= 1  # sin mejoras ni rellenos: no hay nada para elegir
        self.offer = None

    def select(self, index: int) -> None:
        self.selected = index

    def move_selection(self, delta: int) -> None:
        if self.offer:
            self.selected = (self.selected + delta) % len(self.offer)

    def choose(self, index: int, player: Player) -> int:
        """Aplica la opción elegida. Devuelve las monedas que da (solo un relleno da)."""
        if self.offer is None:
            raise RuntimeError("No hay mejoras para elegir")
        if not 0 <= index < len(self.offer):
            return 0  # tecla 3 con solo 2 opciones, por ejemplo
        uid = self.offer[index]
        coins = 0
        if uid in self.fillers:
            coins = apply_filler(uid, player, self.fillers)
        elif self.extra is not None and self.extra.handles(uid):
            self.extra.apply_upgrade(uid)
        else:
            apply_upgrade(uid, player, self.mods, self.levels, self.defs)
        self.pending -= 1
        self.offer = None
        self.next_offer()
        return coins

    def card(self, uid: str) -> CardText:
        if self.extra is not None and self.extra.handles(uid):
            return self.extra.card(uid)
        return card_text(uid, self.levels, self.defs, self.fillers)
