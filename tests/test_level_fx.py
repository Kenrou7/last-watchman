"""Feedback de subir de nivel (#53): anillo, "¡Nivel N!" y jingle, sin apilarse."""

import pygame
import pytest

from game.audio.playback import SilentSound, _mixer_sound, create_effects, play_effects
from game.audio.sfx import LEVEL_UP_SOUND, PCM_MAX, JingleSettings, SoundEffects, jingle_samples
from game.core import config
from game.core.state import GameState
from game.core.validation import DefinitionError
from game.progression import progression_config
from game.progression.level_fx import LEVEL_UP_SETTINGS, LevelUpFeedback, LevelUpSettings
from game.progression.xp import Gem, xp_to_next

DT = 1 / 60
RATE = 44100


class FakeSound:
    def __init__(self) -> None:
        self.volumes: list[float] = []

    def play(self, volume: float) -> None:
        self.volumes.append(volume)


def xp_for(levels: int) -> int:
    """XP justa para subir `levels` niveles desde el 1."""
    base, exponent = progression_config.XP_BASE, progression_config.XP_EXPONENT
    return sum(xp_to_next(n, base, exponent) for n in range(1, levels + 1))


def give_xp(s: GameState, amount: int) -> None:
    """Una gema al lado del jugador: se junta en el próximo frame."""
    s.gems.append(Gem(s.player.x + 20, s.player.y, amount, 6))


def run_with_sound(s: GameState, frames: int) -> FakeSound:
    jingle = FakeSound()
    effects = SoundEffects(FakeSound(), jingle)
    for _ in range(frames):
        s.update(DT)
        play_effects(effects, s)
    return jingle


# --- Disparo: una vez por subida ----------------------------------------------


def test_level_up_triggers_effect_and_sound_once():
    s = GameState(seed=0)
    s.profile.audio.volume = 0.5
    assert not s.level_fx.active
    give_xp(s, xp_for(1))
    jingle = run_with_sound(s, 5)
    assert s.experience.level == 2
    assert s.level_fx.active and s.level_fx.level == 2
    assert s.level_fx.ring_progress is not None and s.level_fx.text_alpha == 255
    assert jingle.volumes == [pytest.approx(0.5 * LEVEL_UP_SOUND.volume)]


def test_effect_ends_after_its_duration():
    fx = LevelUpFeedback()
    fx.trigger(2)
    fx.update(LEVEL_UP_SETTINGS.ring_time)
    assert fx.ring_progress is None and fx.ring_alpha == 0
    assert fx.text_alpha > 0
    fx.update(LEVEL_UP_SETTINGS.duration)
    assert not fx.active and fx.text_alpha == 0


def test_ring_opens_and_fades_while_text_rises():
    fx = LevelUpFeedback()
    fx.trigger(3)
    first = (fx.ring_progress, fx.ring_alpha, fx.text_rise)
    fx.update(LEVEL_UP_SETTINGS.ring_time / 2)
    assert fx.ring_progress is not None and first[0] is not None
    assert fx.ring_progress > first[0]
    assert fx.ring_alpha < first[1] == LEVEL_UP_SETTINGS.ring_alpha
    assert fx.text_rise > first[2] == 0


def test_text_fades_only_at_the_end():
    s = LEVEL_UP_SETTINGS
    fx = LevelUpFeedback()
    fx.trigger(2)
    fx.update(s.text_time - s.text_fade)
    assert fx.text_alpha == 255
    fx.update(s.text_fade / 2)
    assert 0 < fx.text_alpha < 255


# --- Varias subidas: no se apilan ---------------------------------------------


def test_several_levels_in_one_frame_show_one_effect_with_the_last_level():
    s = GameState(seed=0)
    give_xp(s, xp_for(3))
    jingle = run_with_sound(s, 3)
    assert s.experience.level == 4
    assert s.level_fx.level == 4
    assert len(jingle.volumes) == 1


def test_new_level_restarts_the_effect_instead_of_stacking():
    fx = LevelUpFeedback()
    fx.trigger(2)
    assert fx.take_sound() is True
    fx.update(LEVEL_UP_SETTINGS.ring_time * 0.8)
    fx.trigger(3)
    assert fx.level == 3 and fx.ring_progress == 0.0 and fx.text_rise == 0
    assert fx.take_sound() is True  # pasó el `sound_gap`: es otra subida


def test_quick_level_ups_do_not_repeat_the_jingle():
    fx = LevelUpFeedback()
    fx.trigger(2)
    assert fx.take_sound() is True
    fx.update(LEVEL_UP_SETTINGS.sound_gap / 2)
    fx.trigger(3)
    assert fx.level == 3 and fx.ring_progress == 0.0
    assert fx.take_sound() is False


# --- Silencio -----------------------------------------------------------------


def test_muted_has_no_sound_but_same_effect():
    muted, loud = GameState(seed=0), GameState(seed=0)
    muted.profile.audio.muted = True
    sounds = []
    for s in (muted, loud):
        give_xp(s, xp_for(1))
        sounds.append(run_with_sound(s, 4))
    assert sounds[0].volumes == []
    assert len(sounds[1].volumes) == 1
    for attr in ("level", "ring_progress", "ring_alpha", "text_alpha", "text_rise"):
        assert getattr(muted.level_fx, attr) == getattr(loud.level_fx, attr)
    assert muted.level_fx.active


def test_effect_freezes_while_paused():
    s = GameState(seed=0)
    give_xp(s, xp_for(1))
    s.update(DT)
    elapsed = s.level_fx.elapsed
    s.paused = True
    s.update(DT)
    assert s.level_fx.elapsed == elapsed


# --- Validación ----------------------------------------------------------------


@pytest.mark.parametrize(
    "kwargs",
    [
        {"ring_time": 0.0},
        {"text_fade": 2.0},
        {"ring_alpha": 300},
        {"text_rise": -1.0},
        {"sound_gap": 0.0},
    ],
)
def test_invalid_level_up_settings_fail_on_load(kwargs):
    base = {
        "ring_time": 0.5,
        "text_time": 1.5,
        "text_fade": 0.5,
        "text_rise": 20.0,
        "ring_alpha": 200,
        "sound_gap": 0.3,
    }
    with pytest.raises(DefinitionError):
        LevelUpSettings(**{**base, **kwargs})


@pytest.mark.parametrize(
    "kwargs",
    [
        {"notes": (440.0,)},
        {"notes": (660.0, 440.0)},
        {"notes": (0.0, 440.0)},
        {"step": 0.0},
        {"volume": 1.5},
    ],
)
def test_invalid_jingle_settings_fail_on_load(kwargs):
    base = {"notes": (440.0, 660.0), "step": 0.07, "tail": 0.3, "volume": 0.5}
    with pytest.raises(DefinitionError):
        JingleSettings(**{**base, **kwargs})


# --- Síntesis -----------------------------------------------------------------


def test_jingle_is_short_ascending_and_in_range():
    samples = jingle_samples(LEVEL_UP_SOUND, RATE)
    assert len(samples) == round(LEVEL_UP_SOUND.duration * RATE)
    assert LEVEL_UP_SOUND.duration < 1.0
    peak = max(abs(v) for v in samples)
    assert PCM_MAX // 4 < peak <= PCM_MAX
    assert abs(samples[0]) < PCM_MAX // 100  # sin clic al empezar
    assert abs(samples[-1]) < PCM_MAX // 100  # ni al terminar
    assert jingle_samples(LEVEL_UP_SOUND, RATE) == samples  # el mismo en cada carga


def test_jingle_notes_enter_one_after_another():
    """Antes de que entre la segunda nota solo suena la primera: el jingle arranca grave."""
    one_note = JingleSettings((LEVEL_UP_SOUND.notes[0], 2000.0), 0.07, 0.2, 0.5)
    samples = jingle_samples(one_note, RATE)
    second = round(one_note.step * RATE)
    head = samples[: second - 1]
    crossings = sum(1 for a, b in zip(head, head[1:], strict=False) if a < 0 <= b)
    expected = LEVEL_UP_SOUND.notes[0] * one_note.step
    assert crossings == pytest.approx(expected, abs=2)


def test_create_effects_builds_the_jingle_or_stays_silent():
    pygame.mixer.quit()
    assert isinstance(create_effects().level_up, SilentSound)
    pygame.mixer.init()
    try:
        effects = create_effects()
        assert not isinstance(effects.level_up, SilentSound)
        effects.on_level_up(0.5)  # no falla con el driver de audio de prueba
    finally:
        pygame.mixer.quit()
    assert isinstance(
        _mixer_sound((RATE, 32, 2), lambda r: jingle_samples(LEVEL_UP_SOUND, r)), SilentSound
    )


# --- Dibujado -----------------------------------------------------------------


def test_ring_frames_cover_the_configured_radii():
    from game.render.level_up import RING_FRAMES, ring_index, ring_radii

    radii = ring_radii()
    assert radii[0] == progression_config.LEVEL_UP_RING_RADIUS[0]
    assert radii[-1] == progression_config.LEVEL_UP_RING_RADIUS[1]
    assert ring_index(0.0) == 0
    assert ring_index(0.999) == RING_FRAMES - 1
    assert ring_index(1.0) == RING_FRAMES - 1


def test_renderer_draws_prerendered_ring_and_caches_text():
    from game.render.frame import Renderer

    pygame.init()
    screen = pygame.Surface((config.SCREEN_WIDTH, config.SCREEN_HEIGHT))
    renderer = Renderer()
    rings = list(renderer.level_up.rings)
    s = GameState(seed=0)
    s.enemies.clear()
    renderer.draw(screen, s)
    assert renderer.level_up._text_surf is None  # sin subida no arma nada

    give_xp(s, xp_for(1))
    s.update(DT)
    renderer.draw(screen, s)
    text = renderer.level_up._text_surf
    assert text is not None
    s.update(DT)
    renderer.draw(screen, s)
    assert renderer.level_up._text_surf is text  # mismo nivel: no se vuelve a armar
    assert renderer.level_up.rings == rings
