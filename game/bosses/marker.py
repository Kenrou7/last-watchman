"""Dónde está el jefe: flecha en el borde si está fuera de la pantalla, aura si está en la niebla.

Solo la geometría, sin dibujado (game/render/boss.py lo dibuja). Con el jefe
fuera de la vista, la flecha se pega al borde en la dirección que va del
jugador al jefe y se ve más cuanto más cerca está. En la vista pero lejos del
farol, un aura lo delata, más fuerte cuanto más oscuro. Dentro de la luz plena,
nada.
"""

import math
from dataclasses import dataclass

from game.bosses import boss_config
from game.bosses.fight import BossFight
from game.core.camera import Camera
from game.core.validation import require, require_positive
from game.render import render_config

require_positive(
    "config.BOSS_MARKER",
    MARGIN=boss_config.BOSS_MARKER_MARGIN,
    TOP=boss_config.BOSS_MARKER_TOP,
    SIZE=boss_config.BOSS_MARKER_SIZE,
    ANGLES=boss_config.BOSS_MARKER_ANGLES,
    FADE=boss_config.BOSS_MARKER_FADE,
)
require(
    0 <= boss_config.BOSS_MARKER_ALPHA_MIN <= boss_config.BOSS_MARKER_ALPHA_MAX <= 255,
    "config.BOSS_MARKER",
    "hace falta 0 <= ALPHA_MIN <= ALPHA_MAX <= 255",
)
require(0 < boss_config.BOSS_GLOW_ALPHA <= 255, "boss_config.BOSS_GLOW_ALPHA", "fuera de (0, 255]")


@dataclass(frozen=True)
class EdgeMarker:
    """Flecha en el borde: posición en pantalla, rotación cuantizada y opacidad."""

    x: float
    y: float
    angle_index: int  # 0 = hacia la derecha; sube en sentido horario (y hacia abajo)
    alpha: int


@dataclass(frozen=True)
class BossGlow:
    """Aura sobre el jefe, en pantalla, con su opacidad."""

    x: float
    y: float
    alpha: int


Marker = EdgeMarker | BossGlow


def boss_marker(
    fight: BossFight | None, camera: Camera, player: tuple[float, float]
) -> Marker | None:
    """Qué indicador del jefe mostrar (None: sin pelea o con el jefe a la luz)."""
    if fight is None:
        return None
    boss = fight.boss
    bx, by = camera.world_to_screen(boss.x, boss.y)
    px, py = camera.world_to_screen(*player)
    view = (camera.view_w, camera.view_h)
    out = _distance_outside(bx, by, view)
    if out > boss.radius:
        return _edge_marker((px, py), (bx, by), view, out)
    darkness = (
        math.hypot(bx - px, by - py) - render_config.LIGHT_RADIUS
    ) / render_config.LIGHT_FALLOFF
    if darkness <= 0:
        return None
    return BossGlow(bx, by, round(min(darkness, 1.0) * boss_config.BOSS_GLOW_ALPHA))


def _distance_outside(x: float, y: float, view: tuple[int, int]) -> float:
    """Distancia del punto al rectángulo de la pantalla (0 si está adentro)."""
    dx = max(0.0, -x, x - view[0])
    dy = max(0.0, -y, y - view[1])
    return math.hypot(dx, dy)


def _edge_marker(
    origin: tuple[float, float], target: tuple[float, float], view: tuple[int, int], out: float
) -> EdgeMarker:
    m, top = boss_config.BOSS_MARKER_MARGIN, boss_config.BOSS_MARKER_TOP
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
    steps = boss_config.BOSS_MARKER_ANGLES
    index = round(angle / (2 * math.pi) * steps) % steps
    near = 1.0 - min(out / boss_config.BOSS_MARKER_FADE, 1.0)
    lo, hi = boss_config.BOSS_MARKER_ALPHA_MIN, boss_config.BOSS_MARKER_ALPHA_MAX
    return EdgeMarker(x, y, index, round(lo + (hi - lo) * near))


def _ray_exit(o: float, d: float, lo: float, hi: float) -> float:
    """Fracción del rayo o + d·t en la que sale de [lo, hi] en este eje (inf si no sale)."""
    if d > 0:
        return (hi - o) / d
    if d < 0:
        return (lo - o) / d
    return math.inf
