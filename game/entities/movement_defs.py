"""Comportamientos de movimiento de los enemigos (datos de balance).

Cada `EnemyDef` elige uno con `movement`; la lógica de cada comportamiento vive
en game/entities/enemy_movement.py (diccionario `BEHAVIORS`, por `behavior`). Todos usan
el flow field (game/world/navigation.py) cuando no ven al jugador.

  chase:     va derecho al jugador.
  surround:  va a un punto alrededor del jugador en el ángulo propio del
             enemigo, a min(`radius`, `ratio` × distancia) px: de lejos se
             abre hacia su lado y de cerca el punto converge al jugador.
  intercept: va a la posición predicha del jugador: posición + velocidad ×
             `lead_time`, con el adelanto acotado a `max_lead` px y a la
             distancia al jugador (de cerca, lo muerde).
  charge:    se acerca rodeando; a `trigger_range` px o menos y con vista se
             frena, avisa `windup` s, y embiste en línea recta a `speed` px/s
             hasta `distance` px o hasta chocar con un muro. Después queda
             aturdido `stun` s y espera `cooldown` s para volver a embestir.
"""

from dataclasses import dataclass
from typing import ClassVar

from game.core.validation import require, require_positive


@dataclass(frozen=True)
class ChaseDef:
    behavior: ClassVar[str] = "chase"


@dataclass(frozen=True)
class SurroundDef:
    behavior: ClassVar[str] = "surround"
    radius: float  # px: tope del desvío del punto de aproximación
    ratio: float  # desvío / distancia al jugador cuando está cerca

    def __post_init__(self) -> None:
        owner = "movimiento 'surround'"
        require_positive(owner, radius=self.radius, ratio=self.ratio)
        # Con ratio >= 1 el punto queda tan lejos como el jugador y el enemigo no llega nunca.
        require(self.ratio < 1, owner, "ratio debe ser menor que 1")


@dataclass(frozen=True)
class InterceptDef:
    behavior: ClassVar[str] = "intercept"
    lead_time: float  # s de anticipación
    max_lead: float  # px: tope del adelanto

    def __post_init__(self) -> None:
        require_positive("movimiento 'intercept'", lead_time=self.lead_time, max_lead=self.max_lead)


@dataclass(frozen=True)
class ChargeDef:
    behavior: ClassVar[str] = "charge"
    trigger_range: float  # px: a esta distancia o menos (y con vista) empieza el aviso
    windup: float  # s de aviso, quieto
    speed: float  # px/s de la embestida
    distance: float  # px máximos de la embestida
    stun: float  # s aturdido después
    cooldown: float  # s después del aturdimiento antes de poder volver a avisar
    approach: SurroundDef  # cómo se acerca mientras no embiste

    def __post_init__(self) -> None:
        owner = "movimiento 'charge'"
        require_positive(
            owner,
            trigger_range=self.trigger_range,
            windup=self.windup,
            speed=self.speed,
            distance=self.distance,
            stun=self.stun,
            cooldown=self.cooldown,
        )
        require(
            self.distance >= self.trigger_range,
            owner,
            "distance menor que trigger_range: la embestida no llegaría al jugador",
        )


MovementDef = ChaseDef | SurroundDef | InterceptDef | ChargeDef
