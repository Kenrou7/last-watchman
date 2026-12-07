"""Adaptadores de audio: música (game/audio/music.py) y efectos (game/audio/sfx.py)."""

import logging
import random
from array import array
from collections.abc import Callable

import pygame

from game.audio.music import AudioAdapter, MusicDirector, MusicInput
from game.audio.music_defs import MUSIC_SETTINGS, MusicSettings, MusicTrack, require_files
from game.audio.sfx import (
    HURT_SOUND,
    LEVEL_UP_SOUND,
    SoundAdapter,
    SoundEffects,
    jingle_samples,
    pcm_frames,
    thump_samples,
)
from game.core.state import GameState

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


PCM16 = -16  # formato del mixer que pide configure_mixer (16 bits con signo)


class PygameSound:
    """Un efecto pre-generado en un `pygame.mixer.Sound`, en el formato del mixer."""

    def __init__(self, pcm: bytes) -> None:
        self.sound = pygame.mixer.Sound(buffer=pcm)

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


def create_effects() -> SoundEffects:
    """Sintetiza los efectos una vez (después de `pygame.init()`) a la frecuencia del mixer.

    Sin dispositivo de audio, o con un formato de mixer que no es el pedido, quedan mudos.
    """
    mixer = pygame.mixer.get_init()
    return SoundEffects(
        _mixer_sound(mixer, lambda rate: thump_samples(HURT_SOUND, rate)),
        _mixer_sound(mixer, lambda rate: jingle_samples(LEVEL_UP_SOUND, rate)),
    )


def _mixer_sound(mixer: tuple[int, int, int] | None, synth: Callable[[int], array]) -> SoundAdapter:
    """El efecto que sintetiza `synth(frecuencia)`, o uno mudo si el mixer no sirve."""
    if mixer is None:
        return SilentSound()
    rate, size, channels = mixer
    if size != PCM16:
        log.warning("Mixer con formato %s (se esperaba %s): sin efectos de sonido", size, PCM16)
        return SilentSound()
    return PygameSound(pcm_frames(synth(rate), channels))


def play_effects(effects: SoundEffects, state: GameState) -> None:
    """Hace sonar lo que pidió la partida en este frame, con el volumen del perfil."""
    volume = state.profile.audio.effective
    if state.hurt.take_sound():
        effects.on_hurt(volume)
    if state.level_fx.take_sound():
        effects.on_level_up(volume)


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
