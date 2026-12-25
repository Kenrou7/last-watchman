"""Nivel de juego: avance por cuota de kills y niveles de jefe. Sin dibujado.

Es distinto del nivel del jugador (XP, game/progression/xp.py) y del de cada mejora
(game/progression/upgrades.py). Define qué enemigos aparecen y qué tan fuertes son.
"""

from game.world.wave_defs import WaveDef
from game.world.waves import (
    EnemyScaling,
    enemies_for_level,
    is_boss_level,
    kill_quota,
    scaling_for_level,
    wave_for_level,
)


class GameLevel:
    def __init__(self, level: int = 1) -> None:
        self.level = level
        self.kills = 0  # kills que cuentan para la cuota del nivel actual
        self.spawned = 0  # enemigos de la oleada aparecidos en el nivel actual
        self._refresh()

    def _refresh(self) -> None:
        self.wave: WaveDef = wave_for_level(self.level)
        self.scaling: EnemyScaling = scaling_for_level(self.level)
        self.quota = kill_quota(self.level)
        self.enemy_total = enemies_for_level(self.level)

    @property
    def boss_level(self) -> bool:
        """En un nivel de jefe la cuota no cuenta: se pasa solo matando al jefe."""
        return is_boss_level(self.level)

    @property
    def progress(self) -> float:
        """0..1 hacia el próximo nivel (0 en un nivel de jefe hasta matarlo)."""
        return 0.0 if self.boss_level else min(1.0, self.kills / self.quota)

    @property
    def can_spawn(self) -> bool:
        """Queda algún enemigo de la oleada por aparecer (en el jefe rige su ritmo, sin total)."""
        return self.boss_level or self.spawned < self.enemy_total

    def on_spawn(self) -> None:
        self.spawned += 1

    def on_kill(self, is_boss: bool) -> bool:
        """Registra una muerte. Devuelve True si el nivel subió."""
        if self.boss_level:
            if not is_boss:
                return False
        else:
            self.kills += 1
            if self.kills < self.quota:
                return False
        self._advance()
        return True

    def complete_quota(self) -> None:
        """Pasa al nivel siguiente como si se hubiera llegado a la cuota, en un solo paso.

        Para los trucos de debug: el costo no depende de la cuota. No vale en un nivel
        de jefe, que se pasa solo venciendo al jefe.
        """
        if self.boss_level:
            raise ValueError(f"el nivel {self.level} es de jefe: no tiene cuota")
        self._advance()

    def _advance(self) -> None:
        self.level += 1
        self.kills = 0
        self.spawned = 0
        self._refresh()
