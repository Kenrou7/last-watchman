"""Feedback de daño (#48): viñeta roja y golpe sonoro, una vez por golpe real."""

import pygame
import pytest

from game.audio.playback import PygameSound, SilentSound, _mixer_sound, create_effects, play_effects
from game.audio.sfx import (
    HURT_SOUND,
    PCM_MAX,
    SoundEffects,
    ThumpSettings,
    pcm_frames,
    thump_samples,
)
from game.combat.hurt import HURT_SETTINGS, HurtFeedback, HurtSettings
from game.core import config
from game.core.state import GameState
from game.core.validation import DefinitionError
from game.entities import entity_config
from game.entities.enemy import Enemy
from game.entities.player import Player
from game.render import render_config

DT = 1 / 60
RATE = 44100


class FakeSound:
    def __init__(self) -> None:
        self.volumes: list[float] = []

    def play(self, volume: float) -> None:
        self.volumes.append(volume)


def make_player() -> Player:
    return Player(100, 100, 300, 16, max_hp=100, invulnerability=0.5)


def state_with_enemy_on_player() -> GameState:
    s = GameState(seed=1)
    s.player.hp = s.player.max_hp = 10**6  # no muere en la prueba
    s.enemies.append(Enemy(s.player.x, s.player.y, 0, 14, 10, hp=10**6))
    return s


# --- Disparo: una vez por golpe real ------------------------------------------


def test_player_counts_only_real_hits():
    p = make_player()
    p.take_damage(10, "contact")
    p.take_damage(10, "contact")  # invulnerable: no cuenta
    assert p.hits == 1
    p.god = True
    p.tick(1.0)
    p.take_damage(10, "contact")
    assert p.hits == 1


def test_hit_triggers_vignette_and_sound_once():
    p, hurt = make_player(), HurtFeedback()
    hurt.update(DT, p)
    assert hurt.alpha == 0
    assert hurt.take_sound() is False

    p.take_damage(10, "contact")
    hurt.update(DT, p)
    assert hurt.take_sound() is True
    assert hurt.take_sound() is False  # ya se consumió
    hurt.update(DT, p)
    assert hurt.alpha > 0


def test_continuous_contact_does_not_repeat_during_invulnerability():
    s = state_with_enemy_on_player()
    sounds = 0
    for _ in range(int(entity_config.PLAYER_INVULNERABILITY / DT) - 2):
        s.update(DT)
        sounds += s.hurt.take_sound()
    assert sounds == 1
    assert s.player.hits == 1
    for _ in range(6):  # termina la invulnerabilidad: golpe nuevo
        s.update(DT)
        sounds += s.hurt.take_sound()
    assert sounds == 2


# --- Viñeta -------------------------------------------------------------------


def test_vignette_rises_then_fades_out():
    p, hurt = make_player(), HurtFeedback()
    p.take_damage(10, "contact")
    hurt.update(0.0, p)
    assert hurt.alpha == 0  # entra desde 0
    hurt.update(HURT_SETTINGS.rise, p)
    assert hurt.alpha == hurt.peak
    previous = hurt.alpha
    for _ in range(5):
        hurt.update(HURT_SETTINGS.fade / 6, p)
        assert hurt.alpha < previous
        previous = hurt.alpha
    hurt.update(HURT_SETTINGS.fade, p)
    assert hurt.alpha == 0


def test_vignette_is_stronger_with_low_hp():
    healthy, hurt_healthy = make_player(), HurtFeedback()
    healthy.take_damage(1, "contact")
    hurt_healthy.update(DT, healthy)

    dying, hurt_dying = make_player(), HurtFeedback()
    dying.hp = 5
    dying.take_damage(1, "contact")
    hurt_dying.update(DT, dying)

    assert hurt_dying.peak > hurt_healthy.peak
    assert HURT_SETTINGS.min_alpha <= hurt_healthy.peak <= hurt_dying.peak
    assert hurt_dying.peak <= HURT_SETTINGS.max_alpha


@pytest.mark.parametrize(
    "kwargs",
    [
        {"rise": 0.0},
        {"fade": -1.0},
        {"min_alpha": 200, "max_alpha": 100},
        {"max_alpha": 300},
    ],
)
def test_invalid_hurt_settings_fail_on_load(kwargs):
    base = {"rise": 0.05, "fade": 0.3, "min_alpha": 100, "max_alpha": 200}
    with pytest.raises(DefinitionError):
        HurtSettings(**{**base, **kwargs})


# --- Sonido y silencio --------------------------------------------------------


def test_sound_follows_profile_volume():
    s = state_with_enemy_on_player()
    s.profile.audio.volume = 0.5
    fake = FakeSound()
    effects = SoundEffects(fake, FakeSound())
    s.update(DT)
    play_effects(effects, s)
    play_effects(effects, s)  # mismo golpe: no suena dos veces
    assert fake.volumes == [pytest.approx(0.5 * HURT_SOUND.volume)]


def test_muted_has_no_sound_but_same_vignette():
    muted, loud = state_with_enemy_on_player(), state_with_enemy_on_player()
    muted.profile.audio.muted = True
    fakes = {id(muted): FakeSound(), id(loud): FakeSound()}
    for s in (muted, loud):
        effects = SoundEffects(fakes[id(s)], FakeSound())
        for _ in range(3):
            s.update(DT)
            play_effects(effects, s)
    assert fakes[id(muted)].volumes == []
    assert len(fakes[id(loud)].volumes) == 1
    assert muted.hurt.alpha == loud.hurt.alpha > 0


# --- Síntesis -----------------------------------------------------------------


def test_thump_is_short_low_and_in_range():
    samples = thump_samples(HURT_SOUND, RATE)
    assert len(samples) == round(HURT_SOUND.duration * RATE)
    assert max(abs(v) for v in samples) <= PCM_MAX
    assert max(abs(v) for v in samples) > PCM_MAX // 4  # se oye
    assert abs(samples[0]) < PCM_MAX // 100  # sin clic al empezar
    assert abs(samples[-1]) < PCM_MAX // 100  # ni al terminar
    assert thump_samples(HURT_SOUND, RATE) == samples  # el mismo en cada carga


def test_pcm_frames_repeats_each_sample_per_channel():
    from array import array

    samples = array("h", [1, -2, 3])
    assert pcm_frames(samples, 1) == samples.tobytes()
    assert pcm_frames(samples, 2) == array("h", [1, 1, -2, -2, 3, 3]).tobytes()


def test_unexpected_mixer_format_is_silent():
    def synth(rate: int):
        return thump_samples(HURT_SOUND, rate)

    assert isinstance(_mixer_sound(None, synth), SilentSound)
    assert isinstance(_mixer_sound((RATE, 32, 2), synth), SilentSound)


@pytest.mark.parametrize(
    "kwargs",
    [{"duration": 0.0}, {"volume": 1.5}, {"pitch_start": 40.0, "pitch_end": 80.0}],
)
def test_invalid_thump_settings_fail_on_load(kwargs):
    base = {"duration": 0.2, "pitch_start": 120.0, "pitch_end": 50.0, "volume": 0.8}
    with pytest.raises(DefinitionError):
        ThumpSettings(**{**base, **kwargs})


def test_create_effects_with_and_without_mixer():
    pygame.mixer.quit()
    assert isinstance(create_effects().hurt, SilentSound)
    pygame.mixer.init()
    try:
        effects = create_effects()
        assert isinstance(effects.hurt, PygameSound)
        effects.on_hurt(0.5)  # no falla con el driver de audio de prueba
    finally:
        pygame.mixer.quit()


# --- Dibujado -----------------------------------------------------------------


def test_vignette_surface_is_clear_in_center_and_red_on_edges():
    from game.render import palette as pal
    from game.render.art.world import hurt_vignette

    w, h = 320, 180
    surf = hurt_vignette((w, h), pal.HURT_VIGNETTE, render_config.HURT_VIGNETTE_INNER)
    assert surf.get_at((w // 2, h // 2)).a == 0
    for corner in ((0, 0), (w - 1, 0), (0, h - 1), (w - 1, h - 1)):
        assert surf.get_at(corner) == (*pal.HURT_VIGNETTE, 255)
    assert surf.get_at((0, h // 2)).a > 200  # borde de la pantalla, a media altura


def test_renderer_blits_the_prerendered_vignette_only_after_a_hit():
    from game.render.frame import Renderer

    pygame.init()
    screen = pygame.Surface((config.SCREEN_WIDTH, config.SCREEN_HEIGHT))
    renderer = Renderer()
    built = renderer.hurt
    s = state_with_enemy_on_player()
    s.enemies.clear()
    renderer.draw(screen, s)
    before = screen.get_at((0, config.SCREEN_HEIGHT // 2))

    s.enemies.append(Enemy(s.player.x, s.player.y, 0, 14, 10, hp=10**6))
    s.update(DT)
    s.update(DT)
    renderer.draw(screen, s)
    after = screen.get_at((0, config.SCREEN_HEIGHT // 2))
    assert after.r > before.r
    assert renderer.hurt is built  # no se vuelve a armar
