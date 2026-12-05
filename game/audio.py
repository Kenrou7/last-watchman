"""Adaptadores de audio: música (game/music.py) y efectos (game/sfx.py)."""

import io
import logging
import random

import pygame

from game.music import AudioAdapter, MusicDirector, MusicInput
from game.music_defs import MUSIC_SETTINGS, MusicSettings, MusicTrack, require_files
from game.sfx import HURT_SOUND, SoundAdapter, SoundEffects, thump_samples, wav_bytes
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


class PygameSound:
    """Un efecto pre-generado en un `pygame.mixer.Sound` (el mixer lo convierte a su formato)."""

    def __init__(self, wav: bytes) -> None:
        self.sound = pygame.mixer.Sound(file=io.BytesIO(wav))

    def play(self, volume: float) -> None:
        self.sound.set_volume(volume)
        self.sound.play()


class SilentSound:
    def play(self, volume: float) -> None:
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


def create_effects(settings: MusicSettings = MUSIC_SETTINGS) -> SoundEffects:
    """Sintetiza los efectos una vez (después de `pygame.init()`); sin audio, quedan mudos."""
    hurt: SoundAdapter = SilentSound()
    if pygame.mixer.get_init() is not None:
        rate = settings.mixer_frequency
        hurt = PygameSound(wav_bytes(thump_samples(HURT_SOUND, rate), rate))
    return SoundEffects(hurt)


def play_effects(effects: SoundEffects, state: GameState) -> None:
    """Hace sonar lo que pidió la partida en este frame, con el volumen del perfil."""
    if state.hurt.take_sound():
        effects.on_hurt(state.profile.audio.effective)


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
