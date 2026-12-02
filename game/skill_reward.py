"""Recompensa al vencer un jefe: elegir 1 de 2 entre una habilidad nueva o una mejora
de una que se tiene. Sin dibujado.

Si se elige una habilidad nueva sin espacio libre, sigue una segunda oferta:
reemplazar una de las equipadas (se pierden sus mejoras) o descartar la nueva.
Mientras haya oferta el juego está pausado, como al subir de nivel.

Las opciones son textos con prefijo: "learn:coil", "up:coil_damage",
"replace:0", "discard".
"""

import random

from game import config
from game.skills import SkillSlots
from game.upgrades import CardText

LEARN, UPGRADE, REPLACE, DISCARD = "learn:", "up:", "replace:", "discard"


class SkillReward:
    def __init__(
        self, rng: random.Random, skills: SkillSlots, choices: int = config.SKILL_REWARD_CHOICES
    ) -> None:
        self.rng = rng
        self.skills = skills
        self.choices = choices
        self.pending = 0  # jefes vencidos que todavía no eligieron recompensa
        self.offer: list[str] | None = None
        self.selected = 0
        self.learning: str | None = None  # habilidad nueva esperando lugar

    @property
    def choosing(self) -> bool:
        return self.offer is not None

    @property
    def replacing(self) -> bool:
        return self.learning is not None

    def queue(self) -> None:
        self.pending += 1

    def pool(self) -> list[str]:
        owned = self.skills.owned
        new = [LEARN + sid for sid in self.skills.defs if sid not in owned]
        return new + [UPGRADE + uid for uid in self.skills.upgrade_options()]

    def next_offer(self) -> None:
        """Si hay recompensas pendientes, sortea la próxima. Sin opciones se pierden."""
        if self.offer is not None or self.pending == 0:
            return
        pool = self.pool()
        if pool:
            self.offer = self.rng.sample(pool, min(self.choices, len(pool)))
            self.selected = 0
        else:
            self.pending = 0

    def select(self, index: int) -> None:
        self.selected = index

    def move_selection(self, delta: int) -> None:
        if self.offer:
            self.selected = (self.selected + delta) % len(self.offer)

    def choose(self, index: int) -> None:
        if self.offer is None:
            raise RuntimeError("No hay recompensa para elegir")
        if not 0 <= index < len(self.offer):
            return
        option = self.offer[index]
        self.offer = None
        if option.startswith(LEARN):
            self._learn(option.removeprefix(LEARN))
            return
        if option.startswith(UPGRADE):
            self.skills.apply_upgrade(option.removeprefix(UPGRADE))
        elif option.startswith(REPLACE) and self.learning is not None:
            self.skills.equip(self.learning, int(option.removeprefix(REPLACE)))
        self.learning = None
        self.pending -= 1
        self.next_offer()

    def _learn(self, skill_id: str) -> None:
        slot = self.skills.free_slot()
        if slot is None:  # sin lugar: reemplazar una o descartarla
            self.learning = skill_id
            self.offer = [REPLACE + str(i) for i in range(len(self.skills.slots))] + [DISCARD]
            self.selected = 0
            return
        self.skills.equip(skill_id, slot)
        self.pending -= 1
        self.next_offer()

    def card(self, option: str) -> CardText:
        defs = self.skills.defs
        if option.startswith(LEARN):
            d = defs[option.removeprefix(LEARN)]
            return CardText(d.name, d.description, "Habilidad nueva")
        if option.startswith(UPGRADE):
            return self.skills.card(option.removeprefix(UPGRADE))
        if option.startswith(REPLACE):
            slot = int(option.removeprefix(REPLACE))
            old = self.skills.slots[slot]
            name = "-" if old is None else old.d.name
            new = "" if self.learning is None else defs[self.learning].name
            return CardText(f"Reemplazar {name}", f"por {new}", "Se pierden sus mejoras")
        return CardText("Descartar", "Quedarse con las que tenés", "")
