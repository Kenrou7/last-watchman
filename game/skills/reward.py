"""Elecciones de habilidad: la recompensa de un jefe y la subida cada N niveles. Sin dibujado.

- Al vencer un jefe se elige 1 de SKILL_REWARD_CHOICES entre aprender una
  habilidad nueva o subir de nivel una que se tiene.
- Cada SKILL_LEVEL_EVERY niveles de jugador, "Subí una habilidad": se elige cuál
  de las que se tienen sube un nivel (con una sola, igual se muestra).

Se acumulan y se eligen desde la pausa, como las mejoras de nivel. Las opciones
son textos con prefijo: "learn:coil", "up:coil".
"""

import random
from enum import Enum

from game.i18n import t
from game.progression.upgrades import CardText
from game.skills import skill_config
from game.skills.skill_defs import SKILL_LEVEL_EVERY, level_damage_gain
from game.skills.slots import SkillSlots

LEARN, UPGRADE = "learn:", "up:"


class OfferKind(Enum):
    BOSS = "boss"  # recompensa de un jefe
    LEVEL = "level"  # subida cada SKILL_LEVEL_EVERY niveles


class SkillReward:
    def __init__(
        self,
        rng: random.Random,
        skills: SkillSlots,
        choices: int = skill_config.SKILL_REWARD_CHOICES,
        every: int = SKILL_LEVEL_EVERY,
    ) -> None:
        self.rng = rng
        self.skills = skills
        self.choices = choices
        self.every = every
        self.pending = 0  # jefes vencidos que todavía no eligieron recompensa
        self.level_ups = 0  # subidas de habilidad que todavía no se eligieron
        self.offer: list[str] | None = None
        self.kind = OfferKind.BOSS
        self.selected = 0

    @property
    def choosing(self) -> bool:
        return self.offer is not None

    def queue(self) -> None:
        """Un jefe vencido."""
        self.pending += 1

    def on_player_level(self, level: int) -> None:
        """Listener de Experience.on_level_up: cada `every` niveles, una subida."""
        if level % self.every == 0:
            self.level_ups += 1

    def boss_pool(self) -> list[str]:
        owned = self.skills.owned
        new = [LEARN + sid for sid in self.skills.defs if sid not in owned]
        return new + [UPGRADE + sid for sid in owned]

    def next_offer(self) -> None:
        """Si hay recompensas de jefe pendientes, sortea la próxima."""
        if self.offer is not None or self.pending == 0:
            return
        pool = self.boss_pool()
        if not pool:  # sin habilidades definidas no hay nada que dar
            self.pending = 0
            return
        self._show(OfferKind.BOSS, self.rng.sample(pool, min(self.choices, len(pool))))

    def next_level_offer(self) -> None:
        """Si hay subidas pendientes, ofrece subir cualquiera de las que se tienen."""
        if self.offer is not None or self.level_ups == 0:
            return
        owned = self.skills.owned
        if not owned:
            self.level_ups = 0
            return
        self._show(OfferKind.LEVEL, [UPGRADE + sid for sid in owned])

    def _show(self, kind: OfferKind, offer: list[str]) -> None:
        self.kind, self.offer, self.selected = kind, offer, 0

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
            self.skills.learn(option.removeprefix(LEARN))
        else:
            self.skills.level_up(option.removeprefix(UPGRADE))
        if self.kind is OfferKind.BOSS:
            self.pending -= 1
            self.next_offer()
        else:
            self.level_ups -= 1
            self.next_level_offer()

    def card(self, option: str) -> CardText:
        if option.startswith(LEARN):
            sid = option.removeprefix(LEARN)
            return CardText(t(f"skill.{sid}.name"), t(f"skill.{sid}.desc"), t("skill.new"))
        s = self.skills.skill(option.removeprefix(UPGRADE))
        gain = round(100 * level_damage_gain(s.level))
        desc = t("skill.card.level", level=s.level, next=s.level + 1, gain=gain)
        extra = t(f"skill.{s.id}.level", **s.d.per_level)
        return CardText(t(f"skill.{s.id}.name"), desc, extra)
