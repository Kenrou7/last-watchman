"""Pistas de música y parámetros del director (game/audio/music.py).

Los `.ogg` los genera `scripts/make_music.py` a partir de estos datos (la
duración sale de acá). Los datos se validan al importar; que los archivos
existan, al arrancar el audio (`require_files`): el script importa este módulo
antes de que existan.
"""

from dataclasses import dataclass
from enum import Enum
from pathlib import Path

from game.bosses.boss_defs import TIERS
from game.core.validation import require, require_known, require_positive

MUSIC_DIR = Path(__file__).resolve().parents[2] / "assets" / "music"


class Situation(Enum):
    """Qué está pasando en el juego, para la música. El valor es el id en los datos."""

    MENU = "menu"  # menú, tienda y confirmación
    EXPLORE = "explore"
    BOSS = "boss"
    VICTORY = "victory"
    GAME_OVER = "game_over"


# Si coinciden varias, gana la primera (el menú no se superpone con las demás).
PRIORITY = (Situation.GAME_OVER, Situation.VICTORY, Situation.BOSS, Situation.EXPLORE)
# Las que eligen pista según la categoría (y la fase) del jefe.
TIERED = (Situation.BOSS, Situation.VICTORY)
TIER_LABELS = tuple(t.label for t in TIERS)


@dataclass(frozen=True)
class MusicTrack:
    id: str
    situation: Situation
    duration: float  # s; el script sintetiza exactamente esto
    volume: float = 1.0  # relativo al volumen general
    loops: bool = True  # False: suena una vez (la exploración rota al terminar)
    # Jefe y victoria: categorías (BossTierDef.label) que usan esta pista. Vacío = la
    # común, la que suena para cualquier categoría sin pista propia.
    tiers: tuple[str, ...] = ()
    phase: int = 0  # fase del jefe desde la que suena (gana la mayor que ya empezó)

    def __post_init__(self) -> None:
        owner = f"MusicTrack {self.id!r}"
        require_positive(owner, duration=self.duration, volume=self.volume)
        require(self.volume <= 1.0, owner, f"volume debe ser <= 1 (es {self.volume})")
        require(self.phase >= 0, owner, f"phase debe ser >= 0 (es {self.phase})")
        for tier in self.tiers:
            require_known(owner, "categoría de jefe", tier, TIER_LABELS)
        if self.tiers or self.phase:
            require(self.situation in TIERED, owner, "solo jefe y victoria van por categoría")

    @property
    def path(self) -> Path:
        return MUSIC_DIR / f"{self.id}.ogg"


@dataclass(frozen=True)
class MusicSettings:
    fade_out: float  # s que tarda en apagarse la pista que sale
    fade_in: float  # s que tarda en subir la que entra
    volume_steps: tuple[float, ...]  # opciones del menú de pausa, de menor a mayor
    default_volume: float
    # Mixer: la misma frecuencia que los .ogg (sin remuestrear) y un buffer grande.
    # En el navegador el audio se llena desde el hilo principal: con el buffer por
    # defecto (512 muestras) cualquier frame lento corta el sonido.
    mixer_frequency: int
    mixer_buffer: int  # muestras; potencia de 2

    def __post_init__(self) -> None:
        owner = "MusicSettings"
        require_positive(owner, fade_out=self.fade_out, fade_in=self.fade_in)
        buf = self.mixer_buffer
        require_positive(owner, mixer_frequency=self.mixer_frequency, mixer_buffer=buf)
        require(buf & (buf - 1) == 0, owner, f"mixer_buffer debe ser potencia de 2 (es {buf})")
        steps = self.volume_steps
        require(bool(steps), owner, "volume_steps vacío")
        require(list(steps) == sorted(set(steps)), owner, "volume_steps debe ser creciente")
        require(steps[0] > 0 and steps[-1] <= 1, owner, "volume_steps debe estar en (0, 1]")
        require(self.default_volume in steps, owner, "default_volume debe ser un paso")


MUSIC_SETTINGS = MusicSettings(
    fade_out=1.5,
    fade_in=2.0,
    volume_steps=(0.2, 0.4, 0.6, 0.8, 1.0),
    default_volume=0.6,
    mixer_frequency=22050,
    mixer_buffer=4096,  # ~0,19 s: aguanta tirones del frame sin cortes
)

MUSIC_TRACKS: tuple[MusicTrack, ...] = (
    MusicTrack("menu", Situation.MENU, duration=60.0, volume=0.8),
    MusicTrack("explore_fog", Situation.EXPLORE, duration=80.0, loops=False),
    MusicTrack("explore_belfry", Situation.EXPLORE, duration=90.0, loops=False),
    MusicTrack("explore_crypt", Situation.EXPLORE, duration=80.0, loops=False),
    MusicTrack("explore_lantern", Situation.EXPLORE, duration=96.0, loops=False),
    # Jefe: el común (lo usa "Jefe" y cualquier categoría sin tema propio) y, para las
    # demás, un tema y una variante más intensa desde la segunda fase.
    MusicTrack("boss", Situation.BOSS, duration=48.0),
    MusicTrack("super_boss", Situation.BOSS, duration=40.0, tiers=("Super jefe",)),
    MusicTrack("super_boss_rage", Situation.BOSS, duration=32.0, tiers=("Super jefe",), phase=1),
    MusicTrack("mega_boss", Situation.BOSS, duration=40.0, tiers=("Mega jefe",)),
    MusicTrack("mega_boss_rage", Situation.BOSS, duration=32.0, tiers=("Mega jefe",), phase=1),
    MusicTrack("divine", Situation.BOSS, duration=48.0, tiers=("Divinidad",)),
    MusicTrack("divine_rage", Situation.BOSS, duration=36.0, tiers=("Divinidad",), phase=1),
    MusicTrack("victory", Situation.VICTORY, duration=8.0, loops=False),
    MusicTrack(
        "victory_grand",
        Situation.VICTORY,
        duration=14.0,
        loops=False,
        tiers=("Super jefe", "Mega jefe", "Divinidad"),
    ),
    MusicTrack("game_over", Situation.GAME_OVER, duration=10.0, volume=0.9, loops=False),
)


def tracks_for(situation: Situation) -> tuple[MusicTrack, ...]:
    return tuple(t for t in MUSIC_TRACKS if t.situation is situation)


def select_track(
    tracks: tuple[MusicTrack, ...], situation: Situation, tier: str | None = None, phase: int = 0
) -> MusicTrack:
    """La pista de la situación para esa categoría de jefe y fase.

    Entre las que ya empezaron (`phase` <= la actual) gana la de mayor fase: primero
    las propias de la categoría y, si no tiene, las comunes. Así una categoría o una
    fase sin pista propia usa la del jefe común en vez de fallar.
    """
    started = [t for t in tracks if t.situation is situation and t.phase <= phase]
    own = [t for t in started if tier is not None and tier in t.tiers]
    return max(own or [t for t in started if not t.tiers], key=lambda t: t.phase)


def require_files(tracks: tuple[MusicTrack, ...] = MUSIC_TRACKS) -> None:
    """Falla si falta algún `.ogg` (correr `python scripts/make_music.py`)."""
    for t in tracks:
        require(t.path.is_file(), f"MusicTrack {t.id!r}", f"falta el archivo {t.path}")


def _validate_tracks(tracks: tuple[MusicTrack, ...]) -> None:
    ids = [t.id for t in tracks]
    require(len(ids) == len(set(ids)), "MUSIC_TRACKS", "ids repetidos")
    for situation in Situation:
        require(any(t.situation is situation for t in tracks), "MUSIC_TRACKS", f"sin {situation}")
    explore = [t for t in tracks if t.situation is Situation.EXPLORE]
    # Rotar sin repetir necesita al menos dos.
    require(len(explore) >= 2, "MUSIC_TRACKS", "la exploración necesita al menos 2 temas")
    for t in tracks:
        if t.situation in (Situation.VICTORY, Situation.GAME_OVER, Situation.EXPLORE):
            require(not t.loops, "MUSIC_TRACKS", f"{t.id} no debe hacer bucle")
    for situation in TIERED:
        # El fallback de `select_track`: una común desde la fase 0.
        common = [t for t in tracks if t.situation is situation and not t.tiers and not t.phase]
        require(bool(common), "MUSIC_TRACKS", f"{situation} necesita una pista común de fase 0")
        slots = [(tier, t.phase) for t in tracks if t.situation is situation for tier in t.tiers]
        require(
            len(slots) == len(set(slots)),
            "MUSIC_TRACKS",
            f"{situation}: categoría y fase repetidas",
        )


_validate_tracks(MUSIC_TRACKS)
