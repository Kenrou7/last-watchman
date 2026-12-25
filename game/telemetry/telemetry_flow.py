"""Parte de `GameState` (game/core/state.py) para las métricas: el permiso del jugador y
los eventos de la partida. Sin dibujado.

Las partes de la partida (horda, pantallas, tienda) llaman a los `_track_*` de acá en vez
de armar los eventos ellas. Los eventos y sus campos están en game/telemetry/event_defs.py.
"""

from game.bosses.gen import tier_for_level
from game.core.state_base import StateBase
from game.telemetry.consent_view import ConsentOption, ConsentScreen, consent_menu

ABANDON = "abandon"  # causa de run_ended: volvió al menú en plena partida
UNKNOWN_CAUSE = "unknown"  # murió sin un golpe registrado (no debería pasar)


class TelemetryMixin(StateBase):
    # --- Permiso ---------------------------------------------------------------

    @property
    def consent_pending(self) -> bool:
        """Falta preguntar: nunca respondió y todavía no se le mostró en esta sesión."""
        return self.profile.analytics is None and not self.consent_asked

    def open_consent(self) -> None:
        self.consent_menu = consent_menu()
        self.screen = ConsentScreen.ASK

    def answer_consent(self, option: ConsentOption) -> None:
        """Guarda la respuesta del cartel y sigue al menú."""
        self.set_analytics(option is ConsentOption.YES)
        self.consent_asked = True
        self.show_menu()

    def dismiss_consent(self) -> None:
        """Salió del cartel sin responder: sigue sin permiso y no se vuelve a preguntar hoy."""
        self.consent_asked = True
        self.show_menu()

    def set_analytics(self, consent: bool) -> None:
        self.profile.analytics = consent
        self.store.save(self.profile)
        if not consent:
            self.telemetry.forget()

    def toggle_analytics(self) -> None:
        """Opción del menú: "Enviar datos anónimos" (sin responder cuenta como No)."""
        self.set_analytics(self.profile.analytics is not True)

    # --- Eventos ---------------------------------------------------------------

    def _track_run_started(self, game_level: int) -> None:
        self.telemetry.track(
            "run_started", start_level=game_level, shop=dict(self.profile.shop_levels)
        )

    def _track_level_reached(self) -> None:
        self.telemetry.track(
            "level_reached", game_level=self.game_level.level, time=int(self.elapsed)
        )

    def _track_boss_result(self, level: int, won: bool) -> None:
        self.telemetry.track(
            "boss_result", game_level=level, category=tier_for_level(level).key, won=won
        )

    def _track_run_ended(self, cause: str | None) -> None:
        """`cause`: el último golpe de la partida (None si no hubo) o `ABANDON`."""
        self.telemetry.track(
            "run_ended",
            cause=cause or UNKNOWN_CAUSE,
            game_level=self.game_level.level,
            time=int(self.elapsed),
            player_level=self.experience.level,
            coins=self.coins_this_run,
        )

    def _track_death(self) -> None:
        """Cayó el jugador: si estaba en un nivel de jefe, perdió contra él."""
        if self.game_level.boss_level:
            self._track_boss_result(self.game_level.level, won=False)
        self._track_run_ended(self.player.last_hit)

    def _track_shop_purchase(self, item_id: str) -> None:
        self.telemetry.track(
            "shop_purchase",
            item=item_id,
            level=self.profile.shop_levels.get(item_id, 0),
            in_run=self.shop_in_run,
        )
