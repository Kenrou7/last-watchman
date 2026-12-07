"""Obstáculos del mapa: formas y reglas de generación (datos de balance).

Todo se mide en celdas de la grilla gruesa (`ObstacleLayout.cell` px), la misma
que usan la colisión y la navegación de los enemigos (ver game/world/obstacles.py y
game/world/navigation.py). Así, una celda está bloqueada o libre, sin medias tintas.

Formas (`ShapeDef`), en celdas:
  weight: probabilidad relativa de que salga esta forma
  length: (mín, máx) del lado largo
  width:  (mín, máx) del lado corto
  corner: si es True, es un muro en L: un segundo brazo, del mismo rango de
          largo, sale de una punta del primero
"""

from collections.abc import Mapping
from dataclasses import dataclass
from types import MappingProxyType

from game.core.validation import require, require_positive

IntRange = tuple[int, int]


def _require_range(owner: str, name: str, r: IntRange) -> None:
    require(1 <= r[0] <= r[1], owner, f"{name} debe ser (mín, máx) con 1 <= mín <= máx (es {r})")


@dataclass(frozen=True)
class ShapeDef:
    weight: float
    length: IntRange
    width: IntRange
    corner: bool = False

    def __post_init__(self) -> None:
        owner = "forma de obstáculo"
        require_positive(owner, weight=self.weight)
        _require_range(owner, "length", self.length)
        _require_range(owner, "width", self.width)


@dataclass(frozen=True)
class ObstacleLayout:
    """Reglas de generación del mapa.

    cell:         px por celda de la grilla gruesa
    gap:          celdas libres mínimas entre dos obstáculos y entre un obstáculo
                  y el borde. Con 1 o más, el espacio libre queda siempre
                  conectado; 3 celdas (120 px) dejan pasar al jefe.
    coverage:     (mín, máx) de la fracción del mapa cubierta; cada partida
                  sortea un objetivo en ese rango
    start_clear:  px libres garantizados alrededor del punto de inicio
    max_attempts: intentos de colocar formas antes de rendirse
    """

    cell: int
    gap: int
    coverage: tuple[float, float]
    start_clear: float
    max_attempts: int
    shapes: Mapping[str, ShapeDef]

    def __post_init__(self) -> None:
        owner = "obstáculos"
        require_positive(
            owner,
            cell=self.cell,
            gap=self.gap,
            start_clear=self.start_clear,
            max_attempts=self.max_attempts,
        )
        lo, hi = self.coverage
        require(0 <= lo <= hi < 1, owner, f"coverage debe cumplir 0 <= mín <= máx < 1 ({lo}, {hi})")
        require(bool(self.shapes), owner, "shapes vacío")
        object.__setattr__(self, "shapes", MappingProxyType(dict(self.shapes)))


LAYOUT = ObstacleLayout(
    cell=40,
    gap=3,
    coverage=(0.14, 0.18),  # con gap=3 la colocación al azar se satura cerca de 14%
    start_clear=320.0,
    max_attempts=8000,
    shapes={
        # Muros largos de ruinas: arman pasillos y cuellos de botella.
        "wall": ShapeDef(weight=4, length=(8, 22), width=(1, 2)),
        "corner_wall": ShapeDef(weight=2, length=(5, 12), width=(1, 2), corner=True),
        "column": ShapeDef(weight=2, length=(2, 3), width=(2, 3)),
        "tombs": ShapeDef(weight=3, length=(3, 6), width=(2, 3)),
    },
)


@dataclass(frozen=True)
class NavDef:
    """Flow field de los enemigos (game/world/navigation.py).

    radius:       celdas (Chebyshev) alrededor del jugador que cubre el BFS;
                     más lejos, los enemigos van derecho (están fuera de pantalla)
    los_radius:   celdas alrededor del jugador donde se precalcula la línea de vista
    min_interval: s mínimos entre recálculos
    """

    radius: int
    los_radius: int
    min_interval: float

    def __post_init__(self) -> None:
        require_positive(
            "navegación",
            radius=self.radius,
            los_radius=self.los_radius,
            min_interval=self.min_interval,
        )


NAV = NavDef(radius=30, los_radius=10, min_interval=0.25)
