"""Texto del volumen de la música: lo comparten la pausa y las opciones del menú de inicio."""

from game.audio.settings import AudioSettings
from game.i18n import t


def volume_label(audio: AudioSettings) -> str:
    """ "Música: 60 %", o "Música: silencio (M)" si está silenciada."""
    return t("music.muted") if audio.muted else t("music.volume", percent=round(audio.volume * 100))
