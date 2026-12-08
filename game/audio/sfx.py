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
from game.progression import progression_config

PCM_MAX = 32767
ATTACK = 0.004  # s: sin rampa de entrada el golpe hace clic
NOISE_TIME = 0.03  # s de ruido al principio: el "toc" del impacto
NOISE_MIX = 0.35
NOISE_SEED = 48  # el mismo golpe en cada carga
NOTE_DECAY = 7.0  # 1/s: caída de cada nota del jingle (campanita, no órgano)
NOTE_OVERTONE = 0.3  # octava encima de cada nota: le da brillo
NOTE_GAIN = 0.45  # por nota: varias sonando juntas no saturan
FADE_OUT = 0.25  # fracción final del jingle que se apaga a cero (sin clic)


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


@dataclass(frozen=True)
class JingleSettings:
    notes: tuple[float, ...]  # Hz, de grave a agudo
    step: float  # s entre el inicio de una nota y la siguiente
    tail: float  # s que suena la última nota
    volume: float  # relativo al volumen general del perfil

    def __post_init__(self) -> None:
        owner = "JingleSettings"
        require(len(self.notes) >= 2, owner, "hacen falta al menos dos notas")
        require_positive(owner, step=self.step, tail=self.tail, volume=self.volume)
        require_positive(owner, **{f"notes[{i}]": hz for i, hz in enumerate(self.notes)})
        require(self.volume <= 1.0, owner, f"volume debe ser <= 1 (es {self.volume})")
        require(
            all(a < b for a, b in zip(self.notes, self.notes[1:], strict=False)),
            owner,
            "el jingle sube: cada nota más aguda que la anterior",
        )

    @property
    def duration(self) -> float:
        return self.step * (len(self.notes) - 1) + self.tail


LEVEL_UP_SOUND = JingleSettings(
    notes=progression_config.LEVEL_UP_SOUND_NOTES,
    step=progression_config.LEVEL_UP_SOUND_STEP,
    tail=progression_config.LEVEL_UP_SOUND_TAIL,
    volume=progression_config.LEVEL_UP_SOUND_VOLUME,
)


def jingle_samples(settings: JingleSettings, sample_rate: int) -> array:
    """Arpegio ascendente: cada nota entra `step` después de la anterior y se apaga sola."""
    n = max(1, round(settings.duration * sample_rate))
    starts = [round(k * settings.step * sample_rate) for k in range(len(settings.notes))]
    fade_from = n * (1.0 - FADE_OUT)
    out = array("h")
    for i in range(n):
        value = 0.0
        for start, hz in zip(starts, settings.notes, strict=True):
            if i < start:
                break  # las notas van en orden: las siguientes tampoco empezaron
            t = (i - start) / sample_rate
            w = 2 * math.pi * hz * t
            tone = math.sin(w) + NOTE_OVERTONE * math.sin(2 * w)
            value += tone * NOTE_GAIN * min(1.0, t / ATTACK) * math.exp(-NOTE_DECAY * t)
        if i > fade_from:
            value *= (n - i) / (n - fade_from)
        out.append(round(max(-1.0, min(1.0, value)) * PCM_MAX))
    return out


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
    """Hace sonar los efectos que pide la partida, con el volumen del perfil.

    `volume` es el general ya con el silencio aplicado: en 0 no suena nada.
    """

    def __init__(
        self,
        hurt: SoundAdapter,
        level_up: SoundAdapter,
        settings: ThumpSettings = HURT_SOUND,
        jingle: JingleSettings = LEVEL_UP_SOUND,
    ) -> None:
        self.hurt = hurt
        self.level_up = level_up
        self.settings = settings
        self.jingle = jingle

    def on_hurt(self, volume: float) -> None:
        _play(self.hurt, volume, self.settings.volume)

    def on_level_up(self, volume: float) -> None:
        _play(self.level_up, volume, self.jingle.volume)


def _play(sound: SoundAdapter, volume: float, relative: float) -> None:
    if volume > 0:
        sound.play(volume * relative)
