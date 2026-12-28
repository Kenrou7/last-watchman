"""Flecha en el borde de la pantalla que apunta a algo fuera de la vista. Solo geometría.

Lo usan el jefe (game/bosses/marker.py) y los cofres (game/items/chest_marker.py), cada uno
con su `MarkerStyle`. La flecha se pega al borde en la dirección que va del origen
(el jugador) al objetivo y se ve más cuanto más cerca está de entrar en la pantalla.
"""

import math
from dataclasses import dataclass

from game.core.validation import require, require_positive

View = tuple[int, int]


@dataclass(frozen=True)
class MarkerStyle:
    """Dónde se pega la flecha y cómo se desvanece."""

    margin: float  # px del borde de la pantalla donde se pega
    top: float  # px desde arriba: la flecha no se mete debajo del HUD
    angles: int  # rotaciones pre-renderizadas de la flecha
    fade: float  # px fuera de la pantalla en los que llega a su opacidad mínima
    alpha_min: int  # opacidad con el objetivo lejos
    alpha_max: int  # opacidad con el objetivo a punto de entrar en la pantalla

    def __post_init__(self) -> None:
        owner = "indicador de borde"
        require_positive(
            owner, margin=self.margin, top=self.top, angles=self.angles, fade=self.fade
        )
        require(
            0 <= self.alpha_min <= self.alpha_max <= 255,
            owner,
            "hace falta 0 <= alpha_min <= alpha_max <= 255",
        )


@dataclass(frozen=True)
class EdgeMarker:
    """Flecha en el borde: posición en pantalla, rotación cuantizada y opacidad."""

    x: float
    y: float
    angle_index: int  # 0 = hacia la derecha; sube en sentido horario (y hacia abajo)
    alpha: int


def distance_outside(x: float, y: float, view: View) -> float:
    """Distancia del punto al rectángulo de la pantalla (0 si está adentro)."""
    dx = max(0.0, -x, x - view[0])
    dy = max(0.0, -y, y - view[1])
    return math.hypot(dx, dy)


def edge_marker(
    origin: tuple[float, float],
    target: tuple[float, float],
    view: View,
    out: float,
    style: MarkerStyle,
) -> EdgeMarker:
    """La flecha desde `origin` hacia `target` (ambos en pantalla); `out` = distancia fuera."""
    m, top = style.margin, style.top
    (ox, oy), (w, h) = origin, view
    lo_x, hi_x, lo_y, hi_y = m, w - m, top, h - m
    # Si la cámara se frena en el borde del mapa, el jugador puede quedar fuera de la
    # franja donde va la flecha: entonces se corta contra la pantalla y se acomoda adentro.
    if not (lo_x <= ox <= hi_x and lo_y <= oy <= hi_y):
        lo_x, hi_x, lo_y, hi_y = 0, w, 0, h
    dx, dy = target[0] - ox, target[1] - oy
    t = min(_ray_exit(ox, dx, lo_x, hi_x), _ray_exit(oy, dy, lo_y, hi_y))
    x = min(max(ox + dx * t, m), w - m)
    y = min(max(oy + dy * t, top), h - m)
    angle = math.atan2(dy, dx)
    index = round(angle / (2 * math.pi) * style.angles) % style.angles
    near = 1.0 - min(out / style.fade, 1.0)
    lo, hi = style.alpha_min, style.alpha_max
    return EdgeMarker(x, y, index, round(lo + (hi - lo) * near))


def _ray_exit(o: float, d: float, lo: float, hi: float) -> float:
    """Fracción del rayo o + d·t en la que sale de [lo, hi] en este eje (inf si no sale)."""
    if d > 0:
        return (hi - o) / d
    if d < 0:
        return (lo - o) / d
    return math.inf
