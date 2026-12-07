"""Volumen y silencio de la música, guardados en el perfil (game/core/save.py)."""

from dataclasses import dataclass, field

from game.audio.music_defs import MUSIC_SETTINGS


@dataclass
class AudioSettings:
    volume: float = field(default=MUSIC_SETTINGS.default_volume)
    muted: bool = False

    def __post_init__(self) -> None:
        # bool es int: lo descartamos para que `true` en el JSON no pase por volumen.
        if isinstance(self.volume, bool) or not isinstance(self.volume, int | float):
            raise TypeError(f"volume debe ser un número (es {self.volume!r})")
        if not 0.0 <= self.volume <= 1.0:
            raise ValueError(f"volume debe estar entre 0 y 1 (es {self.volume})")
        if not isinstance(self.muted, bool):
            raise TypeError(f"muted debe ser true o false (es {self.muted!r})")

    @property
    def effective(self) -> float:
        """Volumen general que se aplica: 0 si está silenciado."""
        return 0.0 if self.muted else self.volume

    def toggle_mute(self) -> None:
        self.muted = not self.muted

    def next_volume(self) -> None:
        """Pasa al paso siguiente del menú de pausa (después del más alto, vuelve al más bajo).

        Cambiar el volumen también quita el silencio: si no, no se oye el cambio.
        """
        steps = MUSIC_SETTINGS.volume_steps
        self.volume = next((s for s in steps if s > self.volume + 1e-9), steps[0])
        self.muted = False
