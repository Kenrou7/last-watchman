"""Ofertas pendientes de `GameState`: recompensa de jefe, bendición, mejora y subida.

Se eligen de a una desde la pausa ("Mejoras (N)"): subir de nivel no interrumpe la
partida. Sin dibujado.
"""

from game.core.state_base import StateBase
from game.progression.blessings import Blessings
from game.progression.level_up import LevelUpChoices
from game.skills.reward import SkillReward
from game.tutorial.tutorial_defs import Action


class OffersMixin(StateBase):
    def _next_offer(self) -> None:
        """De a una: recompensa del jefe, bendición, mejora de nivel y subida de habilidad.

        Solo se llama eligiendo desde la pausa: subir de nivel no interrumpe la partida.
        """
        for offer in (
            self.skill_reward.next_offer,
            self.blessings.next_offer,
            self.upgrades.next_offer,
            self.skill_reward.next_level_offer,
        ):
            if self.choosing:
                return
            offer()

    @property
    def choosing(self) -> bool:
        """Eligiendo una mejora pendiente: solo después de pedirlo desde la pausa."""
        offers = (self.skill_reward, self.blessings, self.upgrades)
        return self.picking and any(o.choosing for o in offers)

    @property
    def pending_count(self) -> int:
        """Mejoras de nivel, recompensas de jefe, bendiciones y subidas sin elegir."""
        r = self.skill_reward
        return self.upgrades.pending + r.pending + r.level_ups + self.blessings.pending

    def open_pending(self) -> None:
        """Pausa → "Mejoras (N)": muestra las pendientes de a una hasta que no quede ninguna."""
        self.picking = True
        self._next_offer()
        self.picking = self.choosing
        if self.picking:
            self._tutorial_action(Action.OPEN_UPGRADES)

    def close_pending(self) -> None:
        """Vuelve a la pausa; lo que falta elegir queda pendiente (y la oferta, sorteada)."""
        self.picking = False

    @property
    def active_offer(self) -> SkillReward | Blessings | LevelUpChoices:
        """La oferta en pantalla: la recompensa del jefe, la bendición o las mejoras."""
        if self.skill_reward.choosing:
            return self.skill_reward
        return self.blessings if self.blessings.choosing else self.upgrades

    def move_selection(self, delta: int) -> None:
        self.active_offer.move_selection(delta)

    def choose(self, index: int) -> None:
        if self.skill_reward.choosing:
            self.skill_reward.choose(index)
        elif self.blessings.choosing:
            self.blessings.choose(index, self.player, self.upgrades.mods)
        else:
            self.run_coins += self.upgrades.choose(index, self.player)
        self._tutorial_action(Action.CHOOSE_UPGRADE)
        if self.picking:  # sigue con la próxima pendiente; sin ninguna, vuelve a la pausa
            self._next_offer()
            self.picking = self.choosing
