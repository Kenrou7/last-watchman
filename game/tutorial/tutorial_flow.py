"""Parte de `GameState` (game/core/state.py) para el tutorial: qué cartel se ve,
seguir, saltear y repetir, y los avisos de la partida. Sin dibujado.
"""

from game.core.state_base import StateBase
from game.tutorial.tutorial import any_near
from game.tutorial.tutorial_defs import ENEMY_NEAR_DISTANCE, Action, Trigger, TutorialStep
from game.ui.menu import Screen


class TutorialMixin(StateBase):
    @property
    def tutorial_step(self) -> TutorialStep | None:
        """El cartel en pantalla: en la partida (sin la bienvenida) o en la tienda de la pausa."""
        step = self.tutorial.current
        if step is None:
            return None
        playing = self.screen is Screen.PLAYING and not self.welcoming
        return step if playing or (self.screen is Screen.SHOP and self.shop_in_run) else None

    def advance_tutorial(self) -> None:
        """Enter o Espacio: el cartel siguiente (los que piden una acción esperan)."""
        if self.tutorial_step is not None and self.tutorial.advance():
            self._save_tutorial()

    def skip_tutorial(self) -> None:
        """Tecla de saltear: termina todo el tutorial y queda guardado."""
        if self.tutorial_step is not None:
            self.tutorial.skip()
            self._save_tutorial()

    def replay_tutorial(self) -> None:
        """Menú → "Repetir tutorial": desde el principio, sin tocar el progreso de la partida."""
        self.tutorial.reset()
        self._save_tutorial()
        if self.has_progress:
            self.continue_run()
        else:
            self.restart(self.debug.play_level)

    def _tutorial_notify(self, trigger: Trigger) -> None:
        self.tutorial.notify(trigger)

    def _tutorial_action(self, action: Action) -> None:
        if self.tutorial.perform(action):
            self._save_tutorial()

    def _check_enemy_near(self) -> None:
        """Primer enemigo cerca: solo mide si el tutorial lo espera."""
        if self.tutorial.waits_for(Trigger.ENEMY_NEAR) and any_near(
            self.player, self.enemies, ENEMY_NEAR_DISTANCE
        ):
            self.tutorial.notify(Trigger.ENEMY_NEAR)

    def _save_tutorial(self) -> None:
        self.profile.tutorial = self.tutorial.progress
        self.store.save(self.profile)
