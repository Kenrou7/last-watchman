"""Adaptadores de audio del director de música (game/music.py)."""

import logging
import random

import pygame

from game.music import AudioAdapter, MusicDirector, MusicInput
from game.music_defs import MUSIC_SETTINGS, MusicSettings, MusicTrack, require_files
from game.state import GameState

log = logging.getLogger(__name__)


class PygameAudio:
    """Música en streaming con `pygame.mixer.music` (en pygbag también: por eso `.ogg`)."""

    def play(self, track: MusicTrack) -> None:
        pygame.mixer.music.load(str(track.path))
        pygame.mixer.music.play(loops=-1 if track.loops else 0)

    def stop(self) -> None:
        pygame.mixer.music.stop()

    def set_volume(self, volume: float) -> None:
        pygame.mixer.music.set_volume(volume)


class SilentAudio:
    """Sin dispositivo de audio: el juego sigue, sin música."""

    def play(self, track: MusicTrack) -> None:
        pass

    def stop(self) -> None:
        pass

    def set_volume(self, volume: float) -> None:
        pass


def configure_mixer(settings: MusicSettings = MUSIC_SETTINGS) -> None:
    """Fija frecuencia y buffer del mixer. Va antes de `pygame.init()`, que lo abre."""
    pygame.mixer.pre_init(
        frequency=settings.mixer_frequency, channels=2, buffer=settings.mixer_buffer
    )


def create_director() -> MusicDirector:
    """Director con el mixer de pygame (después de `pygame.init()`).

    Falla si falta una pista; si la máquina no tiene audio, lo avisa y sigue en silencio.
    """
    require_files()
    audio: AudioAdapter = PygameAudio()
    if pygame.mixer.get_init() is None:
        log.warning("No hay dispositivo de audio: el juego sigue sin música")
        audio = SilentAudio()
    return MusicDirector(audio, random.Random())


def music_input(state: GameState) -> MusicInput:
    fight = state.boss_fight
    return MusicInput(
        screen=state.screen,
        boss_alive=state.boss is not None,
        bosses_defeated=state.bosses_defeated,
        volume=state.profile.audio.effective,
        boss_tier=None if fight is None else fight.spec.tier.label,
        boss_phase=0 if fight is None else fight.phase,
    )
