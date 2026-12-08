"""Feedback de subir de nivel: anillo que se abre, "¡Nivel N!" y jingle. Lógica pura.

Escucha `Experience.on_level_up`. Varias subidas seguidas no apilan nada: cada
una reinicia el mismo efecto con el último nivel, y el jingle no se repite si el
anterior acaba de empezar (`sound_gap`). El dibujado (game/render/level_up.py)
lee `ring_progress`, `ring_alpha`, `text_alpha` y `text_rise`; el bucle principal
(game/core/app.py) consume `take_sound()`.
"""

from dataclasses import dataclass

from game.core.validation import require, require_positive
from game.progression import progression_config


@dataclass(frozen=True)
class LevelUpSettings:
    ring_time: float  # s que tarda el anillo en abrirse y apagarse
    text_time: float  # s que dura el texto en pantalla
    text_fade: float  # s finales en los que el texto se desvanece
    text_rise: float  # px que sube el texto en todo su tiempo
    ring_alpha: int  # opacidad inicial del anillo (0-255)
    sound_gap: float  # s: otra subida antes de esto no repite el jingle

    def __post_init__(self) -> None:
        owner = "LevelUpSettings"
        require_positive(
            owner,
            ring_time=self.ring_time,
            text_time=self.text_time,
            text_fade=self.text_fade,
            ring_alpha=self.ring_alpha,
            sound_gap=self.sound_gap,
        )
        require(self.text_fade <= self.text_time, owner, "text_fade debe ser <= text_time")
        require(self.ring_alpha <= 255, owner, f"ring_alpha debe ser <= 255 (es {self.ring_alpha})")
        require(self.text_rise >= 0, owner, f"text_rise debe ser >= 0 (es {self.text_rise})")

    @property
    def duration(self) -> float:
        return max(self.ring_time, self.text_time)


LEVEL_UP_SETTINGS = LevelUpSettings(
    ring_time=progression_config.LEVEL_UP_RING_TIME,
    text_time=progression_config.LEVEL_UP_TEXT_TIME,
    text_fade=progression_config.LEVEL_UP_TEXT_FADE,
    text_rise=progression_config.LEVEL_UP_TEXT_RISE,
    ring_alpha=progression_config.LEVEL_UP_RING_ALPHA,
    sound_gap=progression_config.LEVEL_UP_SOUND_GAP,
)


class LevelUpFeedback:
    def __init__(self, settings: LevelUpSettings = LEVEL_UP_SETTINGS) -> None:
        self.settings = settings
        self.level = 0  # último nivel alcanzado (0: nunca subió)
        self.elapsed = settings.duration  # s desde la última subida (terminado: nada en pantalla)
        self._sound_due = False

    def trigger(self, level: int) -> None:
        """Listener de `Experience.on_level_up`: reinicia el efecto con el nivel nuevo."""
        if self.elapsed >= self.settings.sound_gap:
            self._sound_due = True
        self.level = level
        self.elapsed = 0.0

    def update(self, dt: float) -> None:
        self.elapsed = min(self.settings.duration, self.elapsed + dt)

    @property
    def active(self) -> bool:
        return self.elapsed < self.settings.duration

    @property
    def ring_progress(self) -> float | None:
        """De 0 (recién empieza) a 1 (abierto del todo); None si ya terminó."""
        if self.elapsed >= self.settings.ring_time:
            return None
        return self.elapsed / self.settings.ring_time

    @property
    def ring_alpha(self) -> int:
        """Se apaga mientras se abre: fuerte al principio, suave al final."""
        progress = self.ring_progress
        if progress is None:
            return 0
        return round(self.settings.ring_alpha * (1.0 - progress))

    @property
    def text_alpha(self) -> int:
        s = self.settings
        if self.elapsed >= s.text_time:
            return 0
        fade_from = s.text_time - s.text_fade
        if self.elapsed <= fade_from:
            return 255
        return round(255 * (1.0 - (self.elapsed - fade_from) / s.text_fade))

    @property
    def text_rise(self) -> float:
        """Px que ya subió el texto: rápido al principio y frenando."""
        s = self.settings
        t = min(1.0, self.elapsed / s.text_time)
        return s.text_rise * (1.0 - (1.0 - t) ** 2)

    def take_sound(self) -> bool:
        """True una sola vez por jingle: el que lo consume lo hace sonar."""
        due, self._sound_due = self._sound_due, False
        return due
