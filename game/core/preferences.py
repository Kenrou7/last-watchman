"""Preferencias del jugador en `GameState`: idioma y música, guardadas en el perfil."""

from game import i18n
from game.core.state_base import StateBase


class PreferencesMixin(StateBase):
    def apply_language(self, detected: str) -> None:
        """Activa el idioma guardado; si el jugador nunca eligió, `detected`."""
        i18n.set_language(self.profile.language or detected)

    def cycle_language(self) -> None:
        """Selector del menú: pasa al idioma siguiente y lo guarda."""
        self.profile.language = i18n.next_language(i18n.language())
        i18n.set_language(self.profile.language)
        self.store.save(self.profile)

    def toggle_mute(self) -> None:
        self.profile.audio.toggle_mute()
        self.store.save(self.profile)

    def cycle_volume(self) -> None:
        self.profile.audio.next_volume()
        self.store.save(self.profile)
