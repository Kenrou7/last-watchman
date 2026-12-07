"""Corte al pasar de nivel de juego: un respiro con cartel antes del nivel siguiente. Sin dibujado.

Al cumplir la cuota (o vencer al jefe) gemas y monedas van solas hacia el jugador
y se ve "Nivel N" en el centro. Los enemigos que quedan siguen vivos, pero mientras
dura no aparece nadie nuevo: el nivel siguiente (y su jefe) arranca al terminar.
"""

from game.world.wave_defs import LevelBreakDef


class LevelBreak:
    def __init__(self, spec: LevelBreakDef) -> None:
        self.spec = spec
        self.remaining = 0.0  # s que quedan del corte (0 = jugando el nivel)
        self.level = 0  # nivel que anuncia el cartel

    @property
    def active(self) -> bool:
        return self.remaining > 0

    @property
    def progress(self) -> float:
        """0 al empezar el corte, 1 al terminar (para animar el destello)."""
        return 1.0 - self.remaining / self.spec.duration

    def start(self, level: int) -> None:
        self.level = level
        self.remaining = self.spec.duration

    def tick(self, dt: float) -> None:
        self.remaining = max(0.0, self.remaining - dt)
