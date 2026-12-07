"""Volumen y silencio: tecla M, menú de pausa y guardado en el perfil."""

import json

import pygame
import pytest

from game.audio.music_defs import MUSIC_SETTINGS
from game.audio.playback import music_input
from game.audio.settings import AudioSettings
from game.core.save import SAVE_VERSION, SaveStore, parse
from game.core.state import GameState
from game.core.storage import MemoryStorage
from game.ui.controls import handle_event
from game.ui.menu import PauseOption, Screen


def key(k: int) -> pygame.event.Event:
    return pygame.event.Event(pygame.KEYDOWN, key=k)


def test_m_toggles_mute_on_every_screen_and_persists():
    storage = MemoryStorage()
    s = GameState(seed=0, store=SaveStore(storage))
    for show in (s.show_menu, s.open_shop, s.restart):
        show()
        handle_event(s, key(pygame.K_m))
        assert s.profile.audio.muted
        handle_event(s, key(pygame.K_m))
        assert not s.profile.audio.muted
    handle_event(s, key(pygame.K_m))
    assert GameState(seed=0, store=SaveStore(storage)).profile.audio.muted


def test_pause_volume_option_cycles_and_persists():
    storage = MemoryStorage()
    s = GameState(seed=0, store=SaveStore(storage))
    handle_event(s, key(pygame.K_ESCAPE))
    s.pause_menu.select(s.pause_menu.items.index(PauseOption.VOLUME))
    assert s.pause_menu.current is PauseOption.VOLUME
    handle_event(s, key(pygame.K_RETURN))
    assert s.paused  # cambiar el volumen no sale de la pausa
    steps = MUSIC_SETTINGS.volume_steps
    expected = steps[steps.index(MUSIC_SETTINGS.default_volume) + 1]
    assert s.profile.audio.volume == expected
    assert GameState(seed=0, store=SaveStore(storage)).profile.audio.volume == expected


def test_next_volume_wraps_and_unmutes():
    audio = AudioSettings(volume=MUSIC_SETTINGS.volume_steps[-1], muted=True)
    audio.next_volume()
    assert audio.volume == MUSIC_SETTINGS.volume_steps[0] and not audio.muted
    audio = AudioSettings(volume=0.5)  # no es un paso: va al siguiente
    audio.next_volume()
    assert audio.volume == min(v for v in MUSIC_SETTINGS.volume_steps if v > 0.5)


def test_effective_volume():
    assert AudioSettings(volume=0.4).effective == 0.4
    assert AudioSettings(volume=0.4, muted=True).effective == 0.0


@pytest.mark.parametrize(
    ("volume", "muted"), [(1.5, False), (-0.1, False), ("alto", False), (True, False), (0.5, 1)]
)
def test_invalid_audio_settings(volume: object, muted: object):
    with pytest.raises((TypeError, ValueError)):
        AudioSettings(volume=volume, muted=muted)  # type: ignore[arg-type]


def test_v2_save_migrates_with_default_audio():
    v2 = json.dumps({"version": 2, "coins": 9, "shop_levels": {}, "checkpoint": None})
    data = parse(v2)
    assert data.version == SAVE_VERSION and data.coins == 9
    assert data.audio == AudioSettings()


@pytest.mark.parametrize("audio", ['{"volume": 7}', '{"volumen": 0.5}', "[1]", '"fuerte"'])
def test_corrupt_audio_is_dropped_keeping_the_profile(audio: str):
    text = f'{{"version": 3, "coins": 4, "shop_levels": {{}}, "audio": {audio}}}'
    data = parse(text)
    assert data.coins == 4 and data.audio == AudioSettings()


def test_music_input_reflects_the_game():
    s = GameState(seed=0)
    s.restart(10)  # nivel de jefe
    s.profile.audio.muted = True
    s.start_boss_fight()
    got = music_input(s)
    assert got.screen is Screen.PLAYING and got.boss_alive and got.volume == 0.0
    assert got.bosses_defeated == 0
    assert got.boss_tier == "Jefe" and got.boss_phase == 0


def test_music_input_carries_boss_tier_and_phase():
    s = GameState(seed=0)
    s.restart(50)  # super jefe
    fight = s.start_boss_fight()
    fight.phase = 1
    got = music_input(s)
    assert got.boss_tier == "Super jefe" and got.boss_phase == 1


def test_music_input_without_boss_has_no_tier():
    s = GameState(seed=0)
    s.restart(1)
    got = music_input(s)
    assert got.boss_tier is None and got.boss_phase == 0
