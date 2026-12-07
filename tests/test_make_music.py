"""Síntesis de `scripts/make_music.py` sobre pistas cortas: determinista y sin clics."""

import numpy as np
import pytest

from game.audio.music_defs import MUSIC_DIR, MUSIC_TRACKS, MusicTrack, Situation
from scripts.make_music import THEMES, credits_text, pair_themes, render_track
from scripts.music_compose import Layer, Theme
from scripts.music_synth import envelope, reverb

SR = 4000  # baja: alcanza para comparar muestras y es rápido

SHORT = Theme(
    "short", root=50, mode="aeolian", tempo=120, beats=4, progression=(0, 5),
    layers=(
        Layer("chords", "pad"),
        Layer("melody", "bell", octave=1, step=0.5),
        Layer("arpeggio", "music_box", step=0.5),
        Layer("drums", "drum", octave=-1, beats=(0.0, 2.0)),
        Layer("bass", "organ", octave=-1),
        Layer("toll", "bell", every=2),
    ),
    reverb=0.5,
)  # fmt: skip


def short_track(loops: bool) -> MusicTrack:
    return MusicTrack("short", Situation.EXPLORE, duration=4.0, loops=loops)


@pytest.mark.parametrize("loops", [True, False])
def test_same_seed_same_samples(loops: bool):
    a = render_track(SHORT, short_track(loops), sr=SR, seed=1)
    b = render_track(SHORT, short_track(loops), sr=SR, seed=1)
    assert np.array_equal(a, b)
    c = render_track(SHORT, short_track(loops), sr=SR, seed=2)
    assert not np.array_equal(a, c)


def test_track_has_exact_length_stereo_and_no_clipping():
    wave = render_track(SHORT, short_track(False), sr=SR, seed=1)
    assert wave.shape == (4 * SR, 2)
    assert 0.5 < np.abs(wave).max() <= 0.9
    assert np.abs(wave[-1]).max() < 1e-3  # sin bucle: termina en silencio


def test_loop_wraps_tail_to_the_start():
    """En bucle, lo que suena al final sigue por el principio: el empalme no salta."""
    wave = render_track(SHORT, short_track(True), sr=SR, seed=1)
    seam = np.abs(wave[0] - wave[-1]).max()
    assert seam < 5 * np.abs(np.diff(wave, axis=0)).mean() + 1e-3
    assert np.abs(wave[:10]).max() > 1e-3  # la cola de la reverb llega al principio


def test_envelope_starts_and_ends_at_zero():
    env = envelope(1000, SR, attack=0.0, release=0.0)
    assert env[0] == 0.0 and env[-1] == 0.0 and np.max(env) == 1.0


def test_circular_reverb_keeps_length():
    dry = np.zeros((SR, 2))
    dry[-1] = 1.0
    wet = reverb(dry, SR, np.random.default_rng(0), seconds=0.2, mix=1.0, loop=True)
    assert wet.shape == dry.shape and np.abs(wet[:100]).max() > 0


def test_every_game_track_has_a_theme_with_whole_bars():
    for theme, track in pair_themes():
        assert theme.bars_for(track.duration) >= 1


def test_theme_ids_must_match_game_tracks():
    with pytest.raises(ValueError, match="no coinciden"):
        pair_themes(THEMES[1:])


def test_bad_theme_data_fails():
    with pytest.raises(ValueError):
        Layer("solo", "pad")
    with pytest.raises(ValueError):
        Layer("chords", "theremin")
    with pytest.raises(ValueError, match="compases"):
        SHORT.bars_for(3.3)


def test_credits_have_a_line_per_track():
    text = credits_text()
    for track in MUSIC_TRACKS:
        assert f"`{track.id}.ogg`" in text
    assert "(Divinidad, desde la fase 2)" in text


def test_committed_credits_are_up_to_date():
    """Si falla, correr `python scripts/make_music.py` (o sumar la pista nueva)."""
    assert (MUSIC_DIR / "CREDITS.md").read_text(encoding="utf-8") == credits_text()
