"""Dónde está el jefe: flecha en el borde si está fuera de la pantalla, aura si está en la niebla.

Solo la geometría, sin dibujado (game/render/boss.py lo dibuja). Con el jefe
fuera de la vista, la flecha se pega al borde en la dirección que va del
jugador al jefe y se ve más cuanto más cerca está (la geometría de la flecha es
la de game/core/edge_marker.py). En la vista pero lejos del farol, un aura lo
delata, más fuerte cuanto más oscuro. Dentro de la luz plena, nada.
"""

import math
from dataclasses import dataclass

from game.bosses import boss_config
from game.bosses.fight import BossFight
from game.core.camera import Camera
from game.core.edge_marker import EdgeMarker, MarkerStyle, distance_outside, edge_marker
from game.core.validation import require, require_positive
from game.render import render_config

__all__ = ["BOSS_STYLE", "BossGlow", "EdgeMarker", "Marker", "boss_marker"]

BOSS_STYLE = MarkerStyle(
    margin=boss_config.BOSS_MARKER_MARGIN,
    top=boss_config.BOSS_MARKER_TOP,
    angles=boss_config.BOSS_MARKER_ANGLES,
    fade=boss_config.BOSS_MARKER_FADE,
    alpha_min=boss_config.BOSS_MARKER_ALPHA_MIN,
    alpha_max=boss_config.BOSS_MARKER_ALPHA_MAX,
)
require_positive("config.BOSS_MARKER", SIZE=boss_config.BOSS_MARKER_SIZE)
require(0 < boss_config.BOSS_GLOW_ALPHA <= 255, "boss_config.BOSS_GLOW_ALPHA", "fuera de (0, 255]")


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
    out = distance_outside(bx, by, view)
    if out > boss.radius:
        return edge_marker((px, py), (bx, by), view, out, BOSS_STYLE)
    darkness = (
        math.hypot(bx - px, by - py) - render_config.LIGHT_RADIUS
    ) / render_config.LIGHT_FALLOFF
    if darkness <= 0:
        return None
    return BossGlow(bx, by, round(min(darkness, 1.0) * boss_config.BOSS_GLOW_ALPHA))
