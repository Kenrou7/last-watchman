"""Genera la música del juego en `assets/music/*.ogg`. Determinista: semilla fija.

Uso:

    python scripts/make_music.py              # todas las pistas
    python scripts/make_music.py --only boss  # una sola (para ajustar un tema)

Necesita numpy y soundfile (requirements-dev.txt). La duración de cada pista sale
de game/audio/music_defs.py; las ideas de cada tema (tonalidad, tempo, instrumentos y
estructura) están en `THEMES`, para ajustarlas sin tocar el sintetizador.
"""

from __future__ import annotations

import argparse
import logging
import os
import sys
import zlib
from pathlib import Path

import numpy as np
import soundfile as sf

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from game.audio.music_defs import MUSIC_DIR, MUSIC_SETTINGS, MUSIC_TRACKS, MusicTrack  # noqa: E402
from scripts.music_compose import Layer, Theme, compose  # noqa: E402
from scripts.music_synth import Wave, finish, render_notes, reverb  # noqa: E402

log = logging.getLogger("make_music")

SEED = 1888  # cambiarla cambia todas las melodías
# 22,05 kHz alcanza para estos timbres y pesa la mitad que 44,1; el juego abre el
# mixer a la misma frecuencia (game/audio/music_defs.py) para no remuestrear.
SAMPLE_RATE = MUSIC_SETTINGS.mixer_frequency
VORBIS_COMPRESSION = 0.75  # 0 = mejor calidad, 1 = más chico (libsndfile)
# s; el resto de las pistas sin bucle: 2 s
FADE_OUT = {"victory": 1.0, "victory_grand": 2.5, "game_over": 3.0}
EIGHTHS = (0.0, 0.5, 1.0, 1.5, 2.0, 2.5, 3.0, 3.5)  # percusión en corcheas (4/4)

THEMES: tuple[Theme, ...] = (
    # Menú y tienda: caja de música sobre cuerdas y una campanada lejana.
    Theme(
        "menu", root=57, mode="aeolian", tempo=72, beats=3, progression=(0, 5, 3, 4),
        layers=(
            Layer("arpeggio", "music_box", octave=1, gain=0.8, step=0.5, pan=0.2),
            Layer("chords", "pad", octave=-1, gain=0.7),
            Layer("toll", "bell", octave=-1, gain=0.6, every=8, pan=-0.3),
        ),
        reverb=3.0, wet=0.4,
    ),
    # Niebla: cuerdas lentas, bajo de órgano y campanas sueltas.
    Theme(
        "explore_fog", root=50, mode="aeolian", tempo=60, beats=4,
        progression=(0, 0, 5, 5, 3, 3, 4, 4),
        layers=(
            Layer("chords", "pad", gain=0.9),
            Layer("bass", "organ", octave=-1, gain=0.5),
            Layer("melody", "bell", octave=1, gain=0.6, step=2, pan=0.3),
        ),
        reverb=3.5, wet=0.45,
    ),
    # Campanario: órgano frigio en ternario, melodía de campanas y campanada cada 3 compases.
    Theme(
        "explore_belfry", root=52, mode="phrygian", tempo=54, beats=3,
        progression=(0, 1, 6, 0),
        layers=(
            Layer("chords", "organ", gain=0.7),
            Layer("bass", "pad", octave=-1, gain=0.6),
            Layer("melody", "bell", octave=1, gain=0.7, step=1, pan=-0.2),
            Layer("toll", "bell", octave=-1, gain=0.6, every=3, pan=0.3),
        ),
        reverb=3.0, wet=0.4,
    ),
    # Cripta: armonio dórico, latido de timbal y una caja de música que da vueltas.
    Theme(
        "explore_crypt", root=48, mode="dorian", tempo=75, beats=4, progression=(0, 3, 0, 6),
        layers=(
            Layer("chords", "organ", gain=0.6, pan=-0.2),
            Layer("bass", "organ", octave=-1, gain=0.5),
            Layer("arpeggio", "music_box", octave=1, gain=0.35, step=1, pan=0.3),
            Layer("drums", "drum", octave=-1, gain=0.35, beats=(0.0, 0.4)),
            Layer("melody", "pad", octave=1, gain=0.4, step=2),
        ),
        reverb=2.0, wet=0.35,
    ),
    # Farol: menor armónica muy lenta, caja de música y una campana que contesta.
    Theme(
        "explore_lantern", root=55, mode="harmonic", tempo=50, beats=4,
        progression=(0, 3, 4, 0, 5, 3, 4, 4),
        layers=(
            Layer("chords", "pad", octave=-1, gain=0.9),
            Layer("melody", "music_box", octave=1, gain=0.5, step=1),
            Layer("melody", "bell", gain=0.4, step=4, pan=-0.4),
            Layer("bass", "organ", octave=-2, gain=0.4),
        ),
        reverb=4.0, wet=0.5,
    ),
    # Jefe: frigio rápido, timbales, órgano y campanas agudas que no paran.
    Theme(
        "boss", root=50, mode="phrygian", tempo=100, beats=4,
        progression=(0, 0, 1, 0, 0, 0, 6, 1),
        layers=(
            Layer("drums", "drum", octave=-1, gain=0.9, beats=(0.0, 0.75, 1.5, 2.0, 3.0, 3.5)),
            Layer("bass", "organ", octave=-1, gain=0.7),
            Layer("chords", "organ", gain=0.5),
            Layer("melody", "bell", octave=1, gain=0.5, step=0.5, pan=0.25),
            Layer("toll", "bell", octave=-1, gain=0.7, every=4, pan=-0.3),
        ),
        reverb=1.8, wet=0.3,
    ),
    # Super jefe: el del jefe común más pesado; bombo doble y órgano en dos octavas.
    Theme(
        "super_boss", root=48, mode="phrygian", tempo=120, beats=4,
        progression=(0, 1, 0, 6, 0, 1, 5, 6),
        layers=(
            Layer("drums", "drum", octave=-1, gain=1.0, beats=(0.0, 0.5, 1.5, 2.0, 2.5, 3.5)),
            Layer("bass", "organ", octave=-2, gain=0.6),
            Layer("chords", "organ", gain=0.5, pan=-0.2),
            Layer("chords", "organ", octave=1, gain=0.25, pan=0.2),
            Layer("melody", "bell", octave=1, gain=0.5, step=0.5, pan=0.3),
            Layer("toll", "bell", octave=-1, gain=0.7, every=2, pan=-0.3),
        ),
        reverb=1.8, wet=0.3,
    ),
    # Super jefe, segunda fase: más rápido, arpegio de campanas sin respiro.
    Theme(
        "super_boss_rage", root=48, mode="phrygian", tempo=135, beats=4,
        progression=(0, 1, 0, 1, 6, 1, 0, 0),
        layers=(
            Layer("drums", "drum", octave=-1, gain=1.0, beats=EIGHTHS),
            Layer("bass", "organ", octave=-2, gain=0.65),
            Layer("chords", "organ", gain=0.55),
            Layer("arpeggio", "bell", octave=1, gain=0.45, step=0.5, pan=0.3),
            Layer("toll", "bell", octave=-1, gain=0.8, every=2, pan=-0.3),
        ),
        reverb=1.5, wet=0.28,
    ),
    # Mega jefe: menor armónica, coro de cuerdas sobre órgano y timbales graves.
    Theme(
        "mega_boss", root=45, mode="harmonic", tempo=108, beats=4,
        progression=(0, 5, 3, 4, 0, 5, 1, 4),
        layers=(
            Layer("drums", "drum", octave=-2, gain=1.0, beats=(0.0, 0.75, 1.5, 2.0, 3.0, 3.5)),
            Layer("bass", "organ", octave=-2, gain=0.65),
            Layer("chords", "organ", gain=0.5, pan=-0.25),
            Layer("chords", "pad", octave=1, gain=0.45, pan=0.25),
            Layer("melody", "bell", octave=1, gain=0.5, step=0.5, pan=0.2),
            Layer("toll", "bell", octave=-1, gain=0.8, every=2),
        ),
        reverb=2.2, wet=0.32,
    ),
    # Mega jefe, segunda fase: ternario rápido, arpegio y melodía a la vez.
    Theme(
        "mega_boss_rage", root=45, mode="harmonic", tempo=135, beats=3,
        progression=(0, 4, 0, 5, 1, 4),
        layers=(
            Layer("drums", "drum", octave=-2, gain=1.0, beats=(0.0, 1.0, 1.5, 2.0, 2.5)),
            Layer("bass", "organ", octave=-2, gain=0.7),
            Layer("chords", "organ", gain=0.5),
            Layer("chords", "pad", octave=1, gain=0.4),
            Layer("arpeggio", "bell", octave=1, gain=0.4, step=0.5, pan=-0.3),
            Layer("melody", "bell", octave=2, gain=0.3, step=0.5, pan=0.3),
            Layer("toll", "bell", octave=-1, gain=0.8, every=2),
        ),
        reverb=1.8, wet=0.3,
    ),
    # Divinidad: coro de órgano y cuerdas en tres octavas, campanas y timbales solemnes.
    Theme(
        "divine", root=50, mode="harmonic", tempo=90, beats=4,
        progression=(0, 5, 1, 4, 0, 3, 6, 4),
        layers=(
            Layer("drums", "drum", octave=-2, gain=1.0, beats=(0.0, 1.5, 2.0, 3.0)),
            Layer("bass", "organ", octave=-2, gain=0.7),
            Layer("chords", "organ", octave=-1, gain=0.5, pan=-0.3),
            Layer("chords", "pad", gain=0.5, pan=0.3),
            Layer("chords", "organ", octave=1, gain=0.3),
            Layer("melody", "bell", octave=1, gain=0.55, step=1, pan=0.2),
            Layer("arpeggio", "music_box", octave=2, gain=0.25, step=0.5, pan=-0.2),
            Layer("toll", "bell", octave=-1, gain=0.9, every=1),
        ),
        reverb=3.0, wet=0.4,
    ),
    # Divinidad, segunda fase: el coro acelera y las campanas tocan a rebato.
    Theme(
        "divine_rage", root=50, mode="harmonic", tempo=120, beats=4,
        progression=(0, 1, 0, 4, 5, 1, 6, 4),
        layers=(
            Layer("drums", "drum", octave=-2, gain=1.0, beats=EIGHTHS),
            Layer("bass", "organ", octave=-2, gain=0.7),
            Layer("chords", "organ", octave=-1, gain=0.5, pan=-0.3),
            Layer("chords", "pad", gain=0.5, pan=0.3),
            Layer("chords", "organ", octave=1, gain=0.3),
            Layer("arpeggio", "bell", octave=1, gain=0.45, step=0.5, pan=0.2),
            Layer("melody", "bell", octave=2, gain=0.3, step=0.5, pan=-0.2),
            Layer("toll", "bell", octave=-1, gain=0.9, every=1),
        ),
        reverb=2.5, wet=0.35,
    ),
    # Victoria: fanfarria corta en mayor con campanas que suben.
    Theme(
        "victory", root=50, mode="ionian", tempo=90, beats=4, progression=(3, 4, 0),
        layers=(
            Layer("arpeggio", "bell", octave=1, gain=0.6, step=0.5),
            Layer("chords", "organ", gain=0.7),
            Layer("toll", "bell", gain=0.5),
        ),
        reverb=2.5, wet=0.35,
    ),
    # Victoria sobre super jefe en adelante: más larga, con coro y repique de campanas.
    Theme(
        "victory_grand", root=50, mode="ionian", tempo=90, beats=3,
        progression=(0, 3, 4, 5, 3, 4, 0),
        layers=(
            Layer("arpeggio", "bell", octave=1, gain=0.55, step=0.5),
            Layer("chords", "organ", gain=0.7, pan=-0.2),
            Layer("chords", "pad", octave=1, gain=0.4, pan=0.2),
            Layer("bass", "organ", octave=-1, gain=0.5),
            Layer("melody", "bell", octave=2, gain=0.35, step=1, drift=1),
            Layer("toll", "bell", gain=0.6),
        ),
        reverb=3.0, wet=0.4,
    ),
    # Game over: órgano que baja y una campanada que se apaga.
    Theme(
        "game_over", root=50, mode="aeolian", tempo=48, beats=4, progression=(3, 0),
        layers=(
            Layer("chords", "organ", gain=0.8),
            Layer("melody", "bell", octave=1, gain=0.5, step=1, drift=-1),
            Layer("toll", "bell", octave=-1, gain=0.6),
        ),
        reverb=3.5, wet=0.45,
    ),
)  # fmt: skip


def track_seed(track_id: str, seed: int = SEED) -> list[int]:
    """Semilla propia por pista: cambiar o sumar un tema no cambia los demás."""
    return [seed, zlib.crc32(track_id.encode())]


def render_track(theme: Theme, track: MusicTrack, sr: int = SAMPLE_RATE, seed: int = SEED) -> Wave:
    """Muestras estéreo (n, 2) de la pista, entre -1 y 1."""
    rng = np.random.default_rng(track_seed(track.id, seed))
    notes = compose(theme, track.duration, rng)
    dry = render_notes(notes, track.duration, sr, rng, loop=track.loops)
    wet = reverb(dry, sr, rng, theme.reverb, theme.wet, loop=track.loops)
    return finish(wet, sr, fade_out=0.0 if track.loops else FADE_OUT.get(track.id, 2.0))


def pair_themes(themes: tuple[Theme, ...] = THEMES) -> list[tuple[Theme, MusicTrack]]:
    """Cada pista del juego con su tema; falla si sobra o falta alguno."""
    by_id = {t.track_id: t for t in themes}
    tracks = {t.id for t in MUSIC_TRACKS}
    if set(by_id) != tracks:
        raise ValueError(f"temas y pistas no coinciden: {sorted(set(by_id) ^ tracks)}")
    return [(by_id[t.id], t) for t in MUSIC_TRACKS]


def _track_use(track: MusicTrack) -> str:
    """Dónde suena: "boss (Divinidad, desde la fase 2)"."""
    detail = list(track.tiers)
    if track.phase:
        detail.append(f"desde la fase {track.phase + 1}")
    return track.situation.value + (f" ({', '.join(detail)})" if detail else "")


def credits_text(tracks: tuple[MusicTrack, ...] = MUSIC_TRACKS) -> str:
    """CREDITS.md: el origen de toda la música y una línea por pista."""
    lines = [
        f"- `{t.id}.ogg`: {_track_use(t)}, {t.duration:g} s. "
        f"Generada por `scripts/make_music.py`, semilla {SEED}."
        for t in tracks
    ]
    return (
        "# Música\n\n"
        "Música generada por `scripts/make_music.py` "
        f"(semilla {SEED}, {SAMPLE_RATE} Hz, Ogg Vorbis).\n\n"
        "Sin pistas de terceros: para cambiar un tema, editá `THEMES` en el script y "
        "volvé a correrlo.\n\n## Pistas\n\n" + "\n".join(lines) + "\n"
    )


def write_credits(out: Path) -> None:
    (out / "CREDITS.md").write_text(credits_text(), encoding="utf-8")


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--only", help="id de una pista (ej. boss)")
    parser.add_argument("--out", type=Path, default=MUSIC_DIR)
    args = parser.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    args.out.mkdir(parents=True, exist_ok=True)
    for theme, track in pair_themes():
        if args.only and track.id != args.only:
            continue
        path = args.out / f"{track.id}.ogg"
        wave = render_track(theme, track).astype(np.float32)
        sf.write(path, wave, SAMPLE_RATE, format="OGG", subtype="VORBIS",
                 compression_level=VORBIS_COMPRESSION)  # fmt: skip
        log.info("%-16s %5.1f s  %6.0f KB", track.id, track.duration, path.stat().st_size / 1024)
    write_credits(args.out)


if __name__ == "__main__":
    main()
