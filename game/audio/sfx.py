"""Efectos de sonido generados por código: se sintetizan una vez al cargar.

La síntesis es Python puro (el juego no depende de numpy): devuelve muestras
mono de 16 bits que se le pasan al mixer en crudo, en su formato (pygbag no
puede cargar un `Sound` desde un archivo en memoria). Qué
suena y cuándo lo decide `SoundEffects` con un adaptador, así se testea sin audio.
"""

import math
import random
from array import array
from dataclasses import dataclass
from typing import Protocol

from game.combat import combat_config
from game.core.validation import require, require_positive

PCM_MAX = 32767
ATTACK = 0.004  # s: sin rampa de entrada el golpe hace clic
NOISE_TIME = 0.03  # s de ruido al principio: el "toc" del impacto
NOISE_MIX = 0.35
NOISE_SEED = 48  # el mismo golpe en cada carga


@dataclass(frozen=True)
class ThumpSettings:
    duration: float  # s
    pitch_start: float  # Hz
    pitch_end: float  # Hz: más grave que el inicio
    volume: float  # relativo al volumen general del perfil

    def __post_init__(self) -> None:
        owner = "ThumpSettings"
        require_positive(
            owner,
            duration=self.duration,
            pitch_start=self.pitch_start,
            pitch_end=self.pitch_end,
            volume=self.volume,
        )
        require(self.volume <= 1.0, owner, f"volume debe ser <= 1 (es {self.volume})")
        require(self.pitch_end <= self.pitch_start, owner, "el golpe baja de tono, no sube")


HURT_SOUND = ThumpSettings(
    duration=combat_config.HURT_SOUND_DURATION,
    pitch_start=combat_config.HURT_SOUND_PITCH[0],
    pitch_end=combat_config.HURT_SOUND_PITCH[1],
    volume=combat_config.HURT_SOUND_VOLUME,
)


def thump_samples(settings: ThumpSettings, sample_rate: int) -> array:
    """Golpe grave: seno que cae de tono con caída exponencial y un poco de ruido al inicio."""
    n = max(1, round(settings.duration * sample_rate))
    rng = random.Random(NOISE_SEED)
    out = array("h")
    phase = 0.0
    ratio = settings.pitch_end / settings.pitch_start
    for i in range(n):
        t = i / sample_rate
        progress = i / n
        phase += 2 * math.pi * settings.pitch_start * ratio**progress / sample_rate
        env = min(1.0, t / ATTACK) * math.exp(-5.0 * progress) * (1.0 - progress)
        noise = NOISE_MIX * rng.uniform(-1, 1) * max(0.0, 1.0 - t / NOISE_TIME)
        value = (math.sin(phase) * (1 - NOISE_MIX) + noise) * env
        out.append(round(max(-1.0, min(1.0, value)) * PCM_MAX))
    return out


def pcm_frames(samples: array, channels: int) -> bytes:
    """Muestras de 16 bits con signo intercaladas para el mixer (la misma en cada canal)."""
    if channels == 1:
        return samples.tobytes()
    out = array("h", bytes(len(samples) * channels * samples.itemsize))
    for ch in range(channels):
        out[ch::channels] = samples
    return out.tobytes()


class SoundAdapter(Protocol):
    def play(self, volume: float) -> None:
        """Suena una vez con ese volumen final, de 0 a 1."""


class SoundEffects:
    """Hace sonar el golpe cuando el feedback de daño lo pide, con el volumen del perfil."""

    def __init__(self, hurt: SoundAdapter, settings: ThumpSettings = HURT_SOUND) -> None:
        self.hurt = hurt
        self.settings = settings

    def on_hurt(self, volume: float) -> None:
        """`volume` es el general ya con el silencio aplicado: en 0 no suena nada."""
        if volume > 0:
            self.hurt.play(volume * self.settings.volume)
