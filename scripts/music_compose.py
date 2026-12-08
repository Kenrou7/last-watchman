"""Composición para `scripts/make_music.py`: de la idea de un tema (datos) a notas.

Un `Theme` dice tonalidad, modo, tempo, progresión de acordes y capas; cada capa
es una "parte" (acordes, bajo, melodía, arpegio, percusión, campanada) tocada
por un instrumento de `music_synth`.
"""

from collections.abc import Callable
from dataclasses import dataclass

from scripts.music_synth import INSTRUMENTS, Note, Rng

MODES: dict[str, tuple[int, ...]] = {
    "aeolian": (0, 2, 3, 5, 7, 8, 10),
    "phrygian": (0, 1, 3, 5, 7, 8, 10),
    "dorian": (0, 2, 3, 5, 7, 9, 10),
    "harmonic": (0, 2, 3, 5, 7, 8, 11),  # menor armónica
    "ionian": (0, 2, 4, 5, 7, 9, 11),  # solo la fanfarria
}


@dataclass(frozen=True)
class Layer:
    part: str  # chords, bass, melody, arpeggio, drums, toll
    instrument: str
    octave: int = 0  # relativo a la tónica del tema
    gain: float = 1.0
    step: float = 1.0  # beats entre notas (melodía y arpegio)
    pan: float = 0.0
    beats: tuple[float, ...] = (0.0,)  # posiciones dentro del compás (percusión)
    every: int = 1  # cada cuántos compases (campanada)
    drift: int = 0  # tendencia de la melodía: -1 baja, 1 sube

    def __post_init__(self) -> None:
        if self.part not in PARTS:
            raise ValueError(f"parte desconocida: {self.part!r}")
        if self.instrument not in INSTRUMENTS:
            raise ValueError(f"instrumento desconocido: {self.instrument!r}")
        if self.step <= 0 or self.every < 1:
            raise ValueError("step debe ser > 0 y every >= 1")


@dataclass(frozen=True)
class Theme:
    track_id: str  # MusicTrack.id de game/audio/music_defs.py (de ahí sale la duración)
    root: int  # MIDI de la tónica
    mode: str
    tempo: float  # beats por minuto
    beats: int  # por compás
    progression: tuple[int, ...]  # grado del acorde de cada compás (se repite)
    layers: tuple[Layer, ...]
    reverb: float = 2.5  # s de cola
    wet: float = 0.35

    def __post_init__(self) -> None:
        if self.mode not in MODES:
            raise ValueError(f"{self.track_id}: modo desconocido {self.mode!r}")
        if not self.progression or not self.layers:
            raise ValueError(f"{self.track_id}: falta progresión o capas")

    @property
    def beat(self) -> float:
        return 60.0 / self.tempo

    @property
    def bar(self) -> float:
        return self.beat * self.beats

    def bars_for(self, duration: float) -> int:
        """Compases que entran justo en `duration`; falla si no da exacto."""
        bars = round(duration / self.bar)
        if bars < 1 or abs(bars * self.bar - duration) > 1e-6:
            raise ValueError(f"{self.track_id}: {duration} s no es un número entero de compases")
        return bars

    def pitch(self, degree: int, octave: int = 0) -> int:
        """Grado de la escala (puede pasar de 7 o ser negativo) → nota MIDI."""
        scale = MODES[self.mode]
        return self.root + 12 * (octave + degree // 7) + scale[degree % 7]


@dataclass(frozen=True)
class BarContext:
    theme: Theme
    index: int  # número de compás
    start: float  # s
    chord: int  # grado de la tónica del acorde


Part = Callable[[Layer, BarContext, Rng, "MelodyState"], list[Note]]


@dataclass
class MelodyState:
    degree: int = 4  # la melodía arranca en la quinta


def _note(  # noqa: PLR0913, PLR0917 - capa, compás, momento, grado, duración y acento
    layer: Layer, ctx: BarContext, at: float, degree: int, dur: float, accent: float = 1.0
) -> Note:
    midi = ctx.theme.pitch(degree, layer.octave)
    return Note(ctx.start + at, midi, dur, layer.instrument, layer.gain * accent, layer.pan)


def chords(layer: Layer, ctx: BarContext, rng: Rng, _: MelodyState) -> list[Note]:
    """Tríada del compás, sostenida y un poco más larga para que se encadene."""
    return [_note(layer, ctx, 0.0, ctx.chord + i, ctx.theme.bar * 1.2) for i in (0, 2, 4)]


def bass(layer: Layer, ctx: BarContext, rng: Rng, _: MelodyState) -> list[Note]:
    half = ctx.theme.bar / 2
    return [_note(layer, ctx, 0.0, ctx.chord, half * 1.1), _note(layer, ctx, half, ctx.chord, half)]


def melody(layer: Layer, ctx: BarContext, rng: Rng, state: MelodyState) -> list[Note]:
    """Paseo al azar por la escala: arranca cada compás en una nota del acorde."""
    notes = []
    beat = ctx.theme.beat
    steps = max(1, round(ctx.theme.beats / layer.step))
    for i in range(steps):
        if i == 0:
            state.degree = ctx.chord + int(rng.choice((0, 2, 4)))
        elif rng.random() < 0.3:  # silencios: que respire
            continue
        else:
            move = int(rng.choice((-2, -1, -1, 0, 1, 1, 2))) + layer.drift
            state.degree = max(ctx.chord - 3, min(ctx.chord + 9, state.degree + move))
        length = layer.step * beat * float(rng.choice((1.0, 1.5, 2.0)))
        notes.append(_note(layer, ctx, i * layer.step * beat, state.degree, length))
    return notes


ARPEGGIO = (0, 2, 4, 7, 4, 2)


def arpeggio(layer: Layer, ctx: BarContext, rng: Rng, _: MelodyState) -> list[Note]:
    beat, steps = ctx.theme.beat, max(1, round(ctx.theme.beats / layer.step))
    return [
        _note(layer, ctx, i * layer.step * beat, ctx.chord + ARPEGGIO[i % len(ARPEGGIO)], beat)
        for i in range(steps)
    ]


def drums(layer: Layer, ctx: BarContext, rng: Rng, _: MelodyState) -> list[Note]:
    beat = ctx.theme.beat
    return [_note(layer, ctx, b * beat, 0, beat, 1.0 if b == 0 else 0.7) for b in layer.beats]


def toll(layer: Layer, ctx: BarContext, rng: Rng, _: MelodyState) -> list[Note]:
    """Campanada grave en la tónica cada `every` compases."""
    if ctx.index % layer.every:
        return []
    return [_note(layer, ctx, 0.0, 0, ctx.theme.bar)]


PARTS: dict[str, Part] = {
    "chords": chords,
    "bass": bass,
    "melody": melody,
    "arpeggio": arpeggio,
    "drums": drums,
    "toll": toll,
}


def compose(theme: Theme, duration: float, rng: Rng) -> list[Note]:
    """Todas las notas del tema para `duration` segundos."""
    notes: list[Note] = []
    states = [MelodyState() for _ in theme.layers]
    for index in range(theme.bars_for(duration)):
        chord = theme.progression[index % len(theme.progression)]
        ctx = BarContext(theme, index, index * theme.bar, chord)
        for layer, state in zip(theme.layers, states, strict=True):
            notes.extend(PARTS[layer.part](layer, ctx, rng, state))
    return notes
