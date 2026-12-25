"""Pantallas de `GameState`: menú, intro, tienda, pausa y confirmación. Sin dibujado."""

from enum import Enum
from typing import TYPE_CHECKING, cast

from game.core.state_base import StateBase
from game.story.intro import Intro
from game.telemetry.telemetry_flow import ABANDON
from game.tutorial.tutorial_defs import Action
from game.ui.menu import Screen, Selection
from game.ui.menu_items import MAIN_MENU

if TYPE_CHECKING:
    from game.core.state import GameState


class ScreenMixin(StateBase):
    @property
    def game_over(self) -> bool:
        return self.screen is Screen.GAME_OVER

    def show_menu(self) -> None:
        if self.consent_pending:  # la primera vez en la sesión: antes del menú, el permiso
            self.open_consent()
            return
        self.screen = Screen.MENU
        self.main_menu = Selection(self._menu_options())

    def show_title(self) -> None:
        """Al abrir el juego: la intro si nunca se vio; si no, el menú."""
        if self.profile.intro_seen:
            self.show_menu()
        else:
            self.show_intro()

    def show_intro(self) -> None:
        self.screen = Screen.INTRO
        self.intro = Intro()

    def skip_intro(self) -> None:
        """Corta la intro y pasa al menú."""
        self.intro.skip()
        self._update_intro(0.0)

    def advance_intro(self) -> None:
        """Pasa al cuadro siguiente; después del último, al menú."""
        self.intro.advance()
        self._update_intro(0.0)

    def _update_intro(self, dt: float) -> None:
        self.intro.tick(dt)
        if not self.intro.finished:
            return
        if not self.profile.intro_seen:
            self.profile.intro_seen = True
            self.store.save(self.profile)
        self.show_menu()

    def play(self) -> None:
        """Botón "Jugar" / "Partida nueva": con progreso guardado pide confirmación."""
        if self.has_progress:
            self.screen = Screen.CONFIRM_NEW
            self.confirm_menu.reset()
        else:
            self.restart(self.debug.play_level)

    def new_game(self) -> None:
        """Borra punto de guardado y progreso (no monedas ni tienda) y empieza de cero."""
        self.profile.clear_run()
        self.store.save(self.profile)
        self.restart(self.debug.play_level)

    def _menu_options(self) -> list[Enum]:
        """Opciones registradas en game/ui/menus/ que se ven ahora."""
        # Las opciones leen el estado entero (GameState), no solo esta parte.
        return MAIN_MENU.options(cast("GameState", self))

    def open_shop(self) -> None:
        """Tienda desde el menú o al caer: al salir se va al menú."""
        self.screen = Screen.SHOP
        self.shop_in_run = False
        self.shop.reset()

    def open_run_shop(self) -> None:
        """Tienda desde la pausa: deposita las monedas juntadas para poder gastarlas."""
        if self.screen is Screen.PLAYING and self.paused:
            self._deposit_run_coins()
            self.store.save(self.profile)
            self.screen = Screen.SHOP
            self.shop_in_run = True
            self.shop.reset()
            self._tutorial_action(Action.OPEN_SHOP)

    def close_shop(self) -> None:
        """Salir de la tienda: a la pausa si se abrió en partida, si no al menú."""
        if self.shop_in_run:
            self.shop_in_run = False
            self.screen = Screen.PLAYING  # sigue en pausa
        else:
            self.show_menu()

    def set_portrait(self, portrait: bool) -> None:
        """Celular vertical: se pausa y se pide girarlo (el juego es horizontal)."""
        self.touch.portrait = portrait
        if portrait:
            self.touch.release_all()
            if self.in_play:
                self.toggle_pause()

    def toggle_pause(self) -> None:
        """Solo se pausa jugando, fuera de la elección de mejoras y de la bienvenida."""
        if self.screen is Screen.PLAYING and not (self.choosing or self.welcoming or self.reading):
            self.paused = not self.paused
            self.pause_menu.reset()
            if self.paused:
                self._tutorial_action(Action.PAUSE)

    def pause_for_focus_loss(self, now: float | None = None) -> None:
        """El jugador salió de la partida (otra pestaña, otra ventana, fuera de pantalla
        completa): queda en pausa hasta que decida seguir. En menús o ya en pausa, nada."""
        if self.in_play:
            self.paused = True
            self.pause_menu.reset()
            self.auto_pause.mark(now)

    def abandon_run(self) -> None:
        """Volver al menú a mitad de partida: las monedas juntadas se guardan igual."""
        if self.screen is Screen.PLAYING:
            self._bank_run_coins()
            self._track_run_ended(ABANDON)
            self.paused = False
            self.show_menu()
