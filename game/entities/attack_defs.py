"""Ataques a distancia de los enemigos (datos de balance).

Un `EnemyDef` puede tener un `RangedAttackDef` opcional. El ataque es un ciclo:
espera `cooldown` s, y cuando el jugador está a menos de `trigger_range` (y a la
vista si `needs_sight`) entra en aviso durante `windup` s; al terminar el aviso
dispara a la posición del jugador en ese momento.

pattern:
  "aimed": un proyectil hacia el jugador.
  "ring":  `count` proyectiles en anillo; el primero va hacia el jugador.
preferred_distance: si es > 0, el enemigo se queda a esa distancia del jugador
  (± distance_slack): se acerca si está lejos y retrocede si está cerca.
"""

from dataclasses import dataclass

from game.core.validation import require, require_known, require_non_negative, require_positive

PATTERNS = ("aimed", "ring")


@dataclass(frozen=True)
class RangedAttackDef:
    pattern: str
    cooldown: float  # s entre el fin de un disparo y el próximo aviso
    windup: float  # s de aviso antes de disparar
    speed: float  # px/s del proyectil
    damage: int
    radius: float  # px del proyectil
    max_distance: float  # px que recorre el proyectil antes de perderse
    trigger_range: float  # px: más lejos que esto no empieza a atacar
    needs_sight: bool = True
    count: int = 1  # proyectiles por disparo ("ring")
    preferred_distance: float = 0.0
    distance_slack: float = 0.0

    def __post_init__(self) -> None:
        owner = f"ataque a distancia {self.pattern!r}"
        require_known(owner, "pattern", self.pattern, PATTERNS)
        require_positive(
            owner,
            cooldown=self.cooldown,
            windup=self.windup,
            speed=self.speed,
            radius=self.radius,
            max_distance=self.max_distance,
            trigger_range=self.trigger_range,
            count=self.count,
        )
        require_non_negative(
            owner,
            damage=self.damage,
            preferred_distance=self.preferred_distance,
            distance_slack=self.distance_slack,
        )
        require(self.pattern == "ring" or self.count == 1, owner, "count > 1 solo en 'ring'")
        require(
            self.distance_slack < self.preferred_distance or self.preferred_distance == 0,
            owner,
            "distance_slack debe ser menor que preferred_distance",
        )
        require(
            self.preferred_distance + self.distance_slack <= self.trigger_range,
            owner,
            "la distancia preferida queda fuera de trigger_range: nunca dispararía",
        )
