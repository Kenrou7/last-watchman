"""Sintetizador simple para `scripts/make_music.py`: instrumentos, mezcla y reverb.

Solo lo usa el script (numpy está en requirements-dev.txt, no en el juego).
Todo el azar sale del `np.random.Generator` que se pasa: misma semilla, mismas muestras.
"""

from collections.abc import Callable
from dataclasses import dataclass

import numpy as np
import numpy.typing as npt

Wave = npt.NDArray[np.float64]
Rng = np.random.Generator
Instrument = Callable[[float, float, int, Rng], Wave]

MIN_ATTACK = 0.005  # s: un ataque más corto suena como un clic


def midi_to_hz(note: float) -> float:
    return float(440.0 * 2 ** ((note - 69) / 12))


def _time(dur: float, sr: int) -> Wave:
    return np.arange(max(1, round(dur * sr))) / sr


def envelope(n: int, sr: int, attack: float, release: float) -> Wave:
    """Sube lineal en `attack` s, se mantiene y baja lineal en los últimos `release` s."""
    env = np.ones(n)
    a = min(n, max(1, round(max(attack, MIN_ATTACK) * sr)))
    r = min(n - a, max(1, round(max(release, MIN_ATTACK) * sr)))
    env[:a] = np.linspace(0.0, 1.0, a, endpoint=False)
    if r > 0:
        env[n - r :] = np.linspace(1.0, 0.0, r)
    return env


def _additive(freq: float, t: Wave, partials: dict[float, float], sr: int, rng: Rng) -> Wave:
    wave = np.zeros_like(t)
    for ratio, amp in partials.items():
        if freq * ratio < 0.45 * sr:  # lo que pasa de Nyquist sonaría como otra nota
            wave += amp * np.sin(2 * np.pi * freq * ratio * t + rng.uniform(0, 2 * np.pi))
    return wave


# --- Instrumentos: (frecuencia, duración, sample rate, rng) → muestras mono ------

ORGAN_PARTIALS = {1.0: 1.0, 2.0: 0.55, 3.0: 0.3, 4.0: 0.18, 6.0: 0.08, 8.0: 0.04}


def organ(freq: float, dur: float, sr: int, rng: Rng) -> Wave:
    """Órgano / armonio: aditiva con trémolo leve."""
    t = _time(dur, sr)
    tremolo = 1 + 0.04 * np.sin(2 * np.pi * 5.2 * t)
    env = envelope(len(t), sr, 0.12, min(0.6, dur * 0.4))
    return _additive(freq, t, ORGAN_PARTIALS, sr, rng) * tremolo * env * 0.35


def pad(freq: float, dur: float, sr: int, rng: Rng) -> Wave:
    """Cuerdas / pad lento: tres osciladores desafinados con pocos armónicos (filtro implícito)."""
    t = _time(dur, sr)
    wave = np.zeros_like(t)
    for cents in (-8.0, 0.0, 7.0):
        f = freq * 2 ** (cents / 1200)
        wave += _additive(f, t, {n: 1 / n**1.6 for n in range(1, 7)}, sr, rng)
    return wave * envelope(len(t), sr, dur * 0.35, dur * 0.45) * 0.18


# Parciales inarmónicos de campana (proporción, amplitud, decaimiento relativo).
BELL_PARTIALS = (
    (0.56, 1.0, 1.0),
    (0.92, 0.67, 0.9),
    (1.19, 1.0, 0.65),
    (1.71, 1.8, 0.55),
    (2.0, 2.67, 0.33),
    (2.74, 1.67, 0.3),
    (3.0, 1.46, 0.25),
    (3.76, 1.33, 0.2),
    (4.07, 1.33, 0.15),
)


def bell(freq: float, dur: float, sr: int, rng: Rng) -> Wave:
    """Campana: parciales inarmónicos con decaimiento largo (suena al menos 3 s)."""
    t = _time(max(dur, 3.0), sr)
    wave = np.zeros_like(t)
    for ratio, amp, decay in BELL_PARTIALS:
        f = freq * ratio
        if f < 0.45 * sr:
            phase = rng.uniform(0, 2 * np.pi)
            wave += amp * np.exp(-t / (2.2 * decay)) * np.sin(2 * np.pi * f * t + phase)
    return wave * envelope(len(t), sr, 0.002, 0.05) * 0.06


def music_box(freq: float, dur: float, sr: int, rng: Rng) -> Wave:
    """Caja de música: púa metálica corta y brillante."""
    t = _time(max(dur, 1.2), sr)
    tone = _additive(freq, t, {1.0: 1.0, 2.0: 0.25, 5.4: 0.12}, sr, rng)
    return tone * np.exp(-t / 0.45) * envelope(len(t), sr, 0.002, 0.05) * 0.3


def drum(freq: float, dur: float, sr: int, rng: Rng) -> Wave:
    """Percusión grave (timbal): tono que cae de afinación más un golpe de ruido."""
    t = _time(max(dur, 0.9), sr)
    f = freq * (1 + 0.6 * np.exp(-t / 0.04))
    tone = np.sin(2 * np.pi * np.cumsum(f) / sr) * np.exp(-t / 0.35)
    noise = np.convolve(rng.standard_normal(len(t)), np.ones(12) / 12, mode="same")
    hit = noise * np.exp(-t / 0.025)
    return (tone + 0.5 * hit) * envelope(len(t), sr, 0.001, 0.05) * 0.6


INSTRUMENTS: dict[str, Instrument] = {
    "organ": organ,
    "pad": pad,
    "bell": bell,
    "music_box": music_box,
    "drum": drum,
}


# --- Mezcla -----------------------------------------------------------------


@dataclass(frozen=True)
class Note:
    start: float  # s
    midi: float
    dur: float  # s
    instrument: str
    gain: float
    pan: float = 0.0  # -1 izquierda, 1 derecha


def render_notes(notes: list[Note], duration: float, sr: int, rng: Rng, loop: bool) -> Wave:
    """Mezcla estéreo (n, 2). Con `loop`, lo que pasa del final entra por el principio."""
    n = round(duration * sr)
    out = np.zeros((n, 2))
    for note in notes:
        sig = INSTRUMENTS[note.instrument](midi_to_hz(note.midi), note.dur, sr, rng) * note.gain
        angle = (note.pan + 1) * np.pi / 4
        stereo = np.outer(sig, (np.cos(angle), np.sin(angle)))
        _add(out, stereo, round(note.start * sr), loop)
    return out


def _add(out: Wave, sig: Wave, start: int, loop: bool) -> None:
    n = len(out)
    pos, rest = start % n if loop else start, sig
    while len(rest) and pos < n:
        chunk = rest[: n - pos]
        out[pos : pos + len(chunk)] += chunk
        rest = rest[len(chunk) :]
        if not loop:
            return
        pos = 0


def reverb(dry: Wave, sr: int, rng: Rng, seconds: float, mix: float, loop: bool) -> Wave:
    """Reverb por convolución con ruido que decae (distinto por canal: da amplitud).

    Con `loop` la convolución es circular: la cola del final suena al principio y el
    bucle empalma sin corte.
    """
    n = len(dry)
    ir_len = round(seconds * sr)
    t = np.arange(ir_len) / sr
    size = n if loop else int(2 ** np.ceil(np.log2(n + ir_len)))
    wet = np.zeros_like(dry)
    for ch in range(dry.shape[1]):
        noise = np.convolve(rng.standard_normal(ir_len), np.ones(6) / 6, mode="same")
        ir = noise * np.exp(-6.9 * t / seconds)  # -60 dB en `seconds`
        ir /= np.sqrt(np.sum(ir**2))
        spectrum = np.fft.rfft(dry[:, ch], size) * np.fft.rfft(ir, size)
        wet[:, ch] = np.fft.irfft(spectrum, size)[:n]
    return dry * (1 - mix) + wet * mix


def finish(mix: Wave, sr: int, fade_out: float, peak: float = 0.89) -> Wave:
    """Normaliza al pico y, si `fade_out` > 0, apaga los últimos segundos."""
    top = float(np.max(np.abs(mix)))
    out = mix * (peak / top) if top > 0 else mix.copy()
    if fade_out > 0:
        k = min(len(out), round(fade_out * sr))
        out[len(out) - k :] *= np.linspace(1.0, 0.0, k)[:, None]
    return out
