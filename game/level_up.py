"""Elección de mejoras al subir de nivel: cola de elecciones y oferta en pantalla.

Mientras haya una oferta (`choosing`) el juego está pausado. Sin dibujado.
"""

import random

from game import config
from game.player import Player
from game.upgrades import Modifiers, apply_upgrade, roll_offer


class LevelUpChoices:
    def __init__(self, rng: random.Random) -> None:
        self.rng = rng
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
            offer = roll_offer(self.rng, self.levels, config.UPGRADE_CHOICES)
            if offer:
                self.offer, self.selected = offer, 0
                return
            self.pending -= 1  # todo al máximo: no hay nada para elegir
        self.offer = None

    def select(self, index: int) -> None:
        self.selected = index

    def move_selection(self, delta: int) -> None:
        if self.offer:
            self.selected = (self.selected + delta) % len(self.offer)

    def choose(self, index: int, player: Player) -> None:
        if self.offer is None:
            raise RuntimeError("No hay mejoras para elegir")
        if not 0 <= index < len(self.offer):
            return  # tecla 3 con solo 2 opciones, por ejemplo
        apply_upgrade(self.offer[index], player, self.mods, self.levels)
        self.pending -= 1
        self.offer = None
        self.next_offer()
