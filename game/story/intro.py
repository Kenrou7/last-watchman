"""Intro de la historia (docs/historia.md): cuadros de texto con fundido. Sin dibujado.

El final del juego (`FINALE`) usa los mismos cuadros.

Cada cuadro aparece con un fundido, queda un rato y se apaga antes del
siguiente. Se ve sola la primera vez (el perfil guarda que ya se vio) y se
repite desde "Historia" en el menú. Los primeros `lock` segundos no se puede
saltear ni avanzar, así todo jugador ve que hay una historia (carta 63).
"""

from dataclasses import dataclass

from game.core.validation import require, require_positive
from game.i18n import require_keys

FRAME_EPSILON = 1e-6  # s


@dataclass(frozen=True)
class IntroDef:
    frames: tuple[str, ...]  # claves de game/i18n, una por cuadro ("\n" separa líneas)
    hold: float  # s que cada cuadro queda entero en pantalla
    fade: float  # s del fundido de entrada (y otro tanto el de salida)
    lock: float  # s del principio en que no se puede saltear ni avanzar

    def __post_init__(self) -> None:
        owner = "intro"
        require(bool(self.frames), owner, "no tiene cuadros")
        require_positive(owner, hold=self.hold, fade=self.fade)
        require(0 <= self.lock < self.duration, owner, "lock tiene que estar en [0, duración)")
        require_keys(owner, self.frames)

    @property
    def frame_time(self) -> float:
        return self.fade + self.hold + self.fade

    @property
    def duration(self) -> float:
        return self.frame_time * len(self.frames)


INTRO = IntroDef(
    frames=("intro.1", "intro.2", "intro.3", "intro.4", "intro.5"),
    hold=3.2,
    fade=0.8,
    lock=3.0,
)

# El final (nivel 1000, game/story/chronicle.py): mismos cuadros con fundido, sobre el alba.
FINALE = IntroDef(
    frames=("finale.1", "finale.2", "finale.3", "finale.4", "finale.credits"),
    hold=3.6,
    fade=1.0,
    lock=3.0,
)


class Intro:
    """Avance de la intro: qué cuadro va y con qué opacidad."""

    def __init__(self, spec: IntroDef = INTRO) -> None:
        self.spec = spec
        self.elapsed = 0.0
        self.skipped = False

    def tick(self, dt: float) -> None:
        self.elapsed = min(self.elapsed + dt, self.spec.duration)

    @property
    def can_skip(self) -> bool:
        """Pasado el bloqueo inicial: se puede saltear o avanzar (y se muestra el aviso)."""
        return self.elapsed >= self.spec.lock

    def skip(self) -> None:
        self.skipped = True

    def advance(self) -> None:
        """Pasa al principio del cuadro siguiente; desde el último, termina."""
        self.elapsed = min((self.frame + 1) * self.spec.frame_time, self.spec.duration)

    @property
    def finished(self) -> bool:
        return self.skipped or self.elapsed >= self.spec.duration

    @property
    def frame(self) -> int:
        """Índice del cuadro en pantalla (el último, una vez terminada)."""
        # El margen evita que el principio exacto de un cuadro (tras `advance`) caiga en el
        # anterior por redondeo: 19.2 // 4.8 da 3.
        index = int((self.elapsed + FRAME_EPSILON) // self.spec.frame_time)
        return min(index, len(self.spec.frames) - 1)

    @property
    def text_key(self) -> str:
        return self.spec.frames[self.frame]

    @property
    def alpha(self) -> float:
        """Opacidad del cuadro, de 0 a 1: sube en el fundido de entrada y baja en el de salida."""
        if self.finished:
            return 0.0
        t = self.elapsed - self.frame * self.spec.frame_time
        fade = self.spec.fade
        return max(0.0, min(1.0, t / fade, (self.spec.frame_time - t) / fade))
