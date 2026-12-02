"""Director de música con un adaptador de audio falso y tiempo simulado."""

import dataclasses
import random

import pygame
import pytest

from game.audio import configure_mixer
from game.menu import Screen
from game.music import MusicDirector, MusicInput, active_situations, choose_situation
from game.music_defs import (
    MUSIC_SETTINGS,
    MUSIC_TRACKS,
    MusicTrack,
    Situation,
    require_files,
    tracks_for,
)
from game.validation import DefinitionError

DT = 1 / 60


class FakeAudio:
    def __init__(self) -> None:
        self.playing: MusicTrack | None = None
        self.started: list[str] = []
        self.volume = 1.0

    def play(self, track: MusicTrack) -> None:
        self.playing = track
        self.started.append(track.id)

    def stop(self) -> None:
        self.playing = None

    def set_volume(self, volume: float) -> None:
        self.volume = volume


def inp(
    screen: Screen = Screen.PLAYING, boss: bool = False, defeated: int = 0, volume: float = 1.0
) -> MusicInput:
    return MusicInput(screen, boss, defeated, volume)


def make(seed: int = 0) -> tuple[MusicDirector, FakeAudio]:
    audio = FakeAudio()
    return MusicDirector(audio, random.Random(seed)), audio


def run(director: MusicDirector, seconds: float, music_input: MusicInput) -> None:
    for _ in range(round(seconds / DT)):
        director.update(DT, music_input)


def playing_situation(audio: FakeAudio) -> Situation | None:
    return None if audio.playing is None else audio.playing.situation


# --- Prioridades -------------------------------------------------------------


@pytest.mark.parametrize(
    ("screen", "boss", "victory", "expected"),
    [
        (Screen.MENU, False, False, Situation.MENU),
        (Screen.SHOP, False, False, Situation.MENU),
        (Screen.CONFIRM_NEW, False, False, Situation.MENU),
        (Screen.PLAYING, False, False, Situation.EXPLORE),
        (Screen.PLAYING, True, False, Situation.BOSS),
        (Screen.PLAYING, True, True, Situation.VICTORY),
        (Screen.PLAYING, False, True, Situation.VICTORY),
        (Screen.GAME_OVER, True, True, Situation.GAME_OVER),
    ],
)
def test_situation_priority(screen: Screen, boss: bool, victory: bool, expected: Situation):
    assert choose_situation(active_situations(inp(screen, boss), victory)) is expected


@pytest.mark.parametrize(
    ("music_input", "expected"),
    [
        (inp(Screen.MENU), Situation.MENU),
        (inp(Screen.SHOP), Situation.MENU),
        (inp(), Situation.EXPLORE),
        (inp(boss=True), Situation.BOSS),
        (inp(Screen.GAME_OVER, boss=True), Situation.GAME_OVER),
    ],
)
def test_director_plays_the_track_of_each_situation(music_input: MusicInput, expected: Situation):
    director, audio = make()
    run(director, 1.0, music_input)
    assert playing_situation(audio) is expected


def test_change_fades_out_then_fades_in():
    director, audio = make()
    run(director, 3.0, inp(Screen.MENU))
    assert audio.volume == pytest.approx(MUSIC_TRACKS[0].volume)  # entró del todo
    run(director, MUSIC_SETTINGS.fade_out / 2, inp(boss=True))
    assert playing_situation(audio) is Situation.MENU  # todavía se está apagando
    assert 0 < audio.volume < MUSIC_TRACKS[0].volume
    run(director, MUSIC_SETTINGS.fade_out / 2 + 0.1, inp(boss=True))
    assert playing_situation(audio) is Situation.BOSS
    assert audio.volume < 0.2  # arranca bajo y sube
    run(director, MUSIC_SETTINGS.fade_in, inp(boss=True))
    assert audio.volume == pytest.approx(tracks_for(Situation.BOSS)[0].volume)


def test_boss_music_while_the_boss_is_alive():
    director, audio = make()
    run(director, 5.0, inp())
    run(director, 60.0, inp(boss=True))  # el tema del jefe hace bucle
    assert playing_situation(audio) is Situation.BOSS
    assert audio.started.count("boss") == 1


# --- Exploración que rota ------------------------------------------------------


@pytest.mark.parametrize("seed", range(5))
def test_exploration_rotates_without_repeating(seed: int):
    director, audio = make(seed)
    explore = tracks_for(Situation.EXPLORE)
    run(director, sum(t.duration for t in explore) * 3, inp())
    assert len(audio.started) >= 8
    assert all(a != b for a, b in zip(audio.started, audio.started[1:], strict=False))
    assert set(audio.started) <= {t.id for t in explore}


def test_exploration_rotation_is_deterministic_with_seed():
    a, audio_a = make(7)
    b, audio_b = make(7)
    run(a, 400, inp())
    run(b, 400, inp())
    assert audio_a.started == audio_b.started


# --- Victoria y game over ----------------------------------------------------------


def test_victory_plays_then_exploration_returns():
    director, audio = make()
    run(director, 5.0, inp(boss=True))
    before = director.last_explore
    run(director, 0.5, inp(defeated=1))  # el jefe cayó
    run(director, MUSIC_SETTINGS.fade_out + 0.5, inp(defeated=1))
    assert playing_situation(audio) is Situation.VICTORY
    victory = tracks_for(Situation.VICTORY)[0]
    run(director, victory.duration + MUSIC_SETTINGS.fade_out, inp(defeated=1))
    assert playing_situation(audio) is Situation.EXPLORE
    assert audio.playing is not before


def test_game_over_beats_victory_and_does_not_loop():
    director, audio = make()
    run(director, 3.0, inp(boss=True))
    run(director, 3.0, inp(Screen.GAME_OVER, defeated=1))
    assert playing_situation(audio) is Situation.GAME_OVER
    run(director, tracks_for(Situation.GAME_OVER)[0].duration + 1, inp(Screen.GAME_OVER))
    assert audio.playing is None
    assert audio.started.count("game_over") == 1


# --- Volumen --------------------------------------------------------------------


def test_master_volume_and_mute_scale_the_track():
    director, audio = make()
    run(director, 3.0, inp(Screen.MENU, volume=0.5))
    assert audio.volume == pytest.approx(0.5 * MUSIC_TRACKS[0].volume)
    run(director, DT, inp(Screen.MENU, volume=0.0))
    assert audio.volume == 0.0
    assert playing_situation(audio) is Situation.MENU  # silenciar no corta la pista


# --- Datos ----------------------------------------------------------------------


def test_all_track_files_exist():
    require_files()


def test_track_validation():
    with pytest.raises(DefinitionError):
        MusicTrack("x", Situation.MENU, duration=0)
    with pytest.raises(DefinitionError):
        MusicTrack("x", Situation.MENU, duration=10, volume=1.5)
    with pytest.raises(DefinitionError, match="falta el archivo"):
        require_files((MusicTrack("no_existe", Situation.MENU, duration=10),))


def test_mixer_settings_validation():
    with pytest.raises(DefinitionError, match="potencia de 2"):
        dataclasses.replace(MUSIC_SETTINGS, mixer_buffer=3000)
    with pytest.raises(DefinitionError):
        dataclasses.replace(MUSIC_SETTINGS, mixer_frequency=0)


def test_mixer_uses_a_big_buffer_before_init(monkeypatch: pytest.MonkeyPatch):
    """El buffer por defecto (512) corta la música en el navegador ante un frame lento."""
    calls: list[dict[str, int]] = []
    monkeypatch.setattr(pygame.mixer, "pre_init", lambda **kw: calls.append(kw))
    configure_mixer()
    expected = dict(
        frequency=MUSIC_SETTINGS.mixer_frequency, channels=2, buffer=MUSIC_SETTINGS.mixer_buffer
    )
    assert calls == [expected]
    assert MUSIC_SETTINGS.mixer_buffer >= 2048
