"""Modo debug: dónde existe, qué trucos tiene y su estado. Sin pygame ni dibujado.

Existe en desktop y en los previews; en producción (el host de Pages) no se
puede prender. Los trucos los aplica game/core/cheats.py con la lógica real del
juego; las teclas están en game/ui/input.py.
"""

import sys
from collections.abc import Collection, Sequence
from dataclasses import dataclass
from enum import Enum

from game.core import config
from game.core.validation import require


class Cheat(Enum):
    """Truco del modo debug; el valor es su nombre corto para el indicador y la ayuda."""

    GOD = "invulnerable"
    HEAL = "vida al máximo"
    KILL_ALL = "matar a todos"
    NEXT_LEVEL = "completar nivel"
    NEXT_BOSS = "próximo jefe"
    LEVEL_UP = "subir nivel de jugador"
    COINS = f"+{config.DEBUG_COINS} monedas"
    SPEED = "velocidad x1/x2/x4"


def debug_allowed(
    host: str | None, production_hosts: Collection[str] = config.DEBUG_PRODUCTION_HOSTS
) -> bool:
    """None = desktop (sin navegador). En el navegador, todo host menos el de producción."""
    return host is None or host.lower() not in production_hosts


def current_host() -> str | None:
    """El host de la página en pygbag; None en desktop."""
    if sys.platform != "emscripten":
        return None
    import platform  # noqa: PLC0415  # en pygbag, `platform.window` es el window de JS

    return str(platform.window.location.hostname)


def validate_time_scales(scales: Sequence[float]) -> None:
    owner = "modo debug"
    require(len(scales) > 0, owner, "DEBUG_TIME_SCALES no puede estar vacío")
    require(scales[0] == 1.0, owner, "la primera velocidad tiene que ser x1")
    require(all(s > 0 for s in scales), owner, "las velocidades tienen que ser > 0")


validate_time_scales(config.DEBUG_TIME_SCALES)


@dataclass
class DebugState:
    """Si se puede prender, si está prendido y los trucos que duran (invulnerable, velocidad)."""

    allowed: bool = False
    active: bool = False
    show_help: bool = False
    god: bool = False
    speed_index: int = 0
    start_level: int = 1  # nivel de juego de la próxima partida (solo con debug activo)

    def toggle(self) -> bool:
        """F1: prende o apaga. En producción no hace nada. Devuelve si cambió."""
        if not self.allowed:
            return False
        self.active = not self.active
        return True

    def toggle_help(self) -> None:
        if self.active:
            self.show_help = not self.show_help

    @property
    def invulnerable(self) -> bool:
        """Los trucos que duran solo valen con el modo prendido."""
        return self.active and self.god

    @property
    def time_scale(self) -> float:
        return config.DEBUG_TIME_SCALES[self.speed_index] if self.active else 1.0

    def cycle_speed(self) -> None:
        self.speed_index = (self.speed_index + 1) % len(config.DEBUG_TIME_SCALES)

    def change_start_level(self, delta: int) -> None:
        level = self.start_level + delta
        self.start_level = max(1, min(config.DEBUG_MAX_START_LEVEL, level))

    @property
    def play_level(self) -> int:
        """Nivel de juego donde arranca "Jugar"."""
        return self.start_level if self.active else 1

    def status(self) -> str:
        """Indicador: "DEBUG", los trucos activos y cómo ver las teclas."""
        parts = ["DEBUG"]
        if self.god:
            parts.append("invulnerable")
        if self.time_scale != 1.0:
            parts.append(f"x{self.time_scale:g}")
        parts.append("F2: ocultar teclas" if self.show_help else "F2: teclas")
        return " · ".join(parts)
