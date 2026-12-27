"""Progreso de `GameState`: monedas, punto de guardado, "Continuar" y tienda. Sin dibujado.

El guardado en sí está en game/core/save.py y la foto del progreso en
game/progression/progress.py.
"""

from game.core import config
from game.core.state_base import StateBase
from game.progression.progress import Checkpoint, restore, snapshot
from game.progression.shop import apply_level, buy


class ProgressMixin(StateBase):
    def _deposit_run_coins(self) -> None:
        self.profile.coins += self.run_coins
        self.banked_coins += self.run_coins
        self.run_coins = 0

    def _bank_run_coins(self) -> None:
        """Al morir o abandonar: deposita las monedas y guarda el progreso."""
        self._deposit_run_coins()
        self._save_progress()

    def _save_progress(self) -> None:
        self.profile.progress = snapshot(
            self.experience,
            self.upgrades,
            self.weapons,
            self.skills,
            self.skill_reward,
            self.blessings,
            self.welcome_bosses,
        )
        self.store.save(self.profile)

    def _on_boss_defeated(self, boss_level: int) -> None:
        self.bosses_defeated += 1
        self.profile.checkpoint = Checkpoint(boss_level)
        self.checkpoint_notice = config.CHECKPOINT_NOTICE_TIME
        self.skill_reward.queue()
        self._grant_story(boss_level)
        self._save_progress()

    @property
    def has_progress(self) -> bool:
        return self.profile.progress is not None or self.profile.checkpoint is not None

    @property
    def continue_level(self) -> int:
        """Nivel de juego donde arranca "Continuar": el siguiente al último jefe vencido."""
        cp = self.profile.checkpoint
        return 1 if cp is None else cp.next_level

    def continue_run(self) -> None:
        """Arranca con todo el progreso guardado, vida llena y sin enemigos."""
        self.restart(self.continue_level)
        if self.profile.progress is not None:
            self.weapons = restore(
                self.profile.progress,
                self.player,
                self.experience,
                self.upgrades,
                self.skills,
                self.skill_reward,
                self.blessings,
            )
            self.welcome_bosses = self.profile.progress.welcome_bosses

    @property
    def welcoming(self) -> bool:
        """Pantalla de bienvenida a las habilidades (guardado de antes de que existieran)."""
        return self.welcome_bosses is not None

    def dismiss_welcome(self) -> None:
        """Cierra la bienvenida y guarda: no vuelve a aparecer."""
        if self.welcoming:
            self.welcome_bosses = None
            self._save_progress()

    @property
    def total_coins(self) -> int:
        return self.profile.coins

    @property
    def coins_this_run(self) -> int:
        """Monedas juntadas en la partida, depositadas o no."""
        return self.banked_coins + self.run_coins

    @property
    def coins_with_run(self) -> int:
        """Total guardado más lo juntado sin depositar: el total que queda al terminar."""
        return self.profile.coins + self.run_coins

    def buy_permanent(self, item_id: str) -> bool:
        """Compra en la tienda y guarda. False si no alcanzan las monedas.

        En la tienda de la pausa la compra además se nota ya, en la partida actual.
        """
        bought = buy(self.profile, item_id)
        if bought:
            if self.shop_in_run:
                apply_level(item_id, self.player, self.upgrades.mods)
            self.store.save(self.profile)
            self._track_shop_purchase(item_id)
        return bought
