"""Flecha en el borde que apunta al cofre más cercano que está fuera de la pantalla.

Solo la geometría, con el estilo de los cofres (game/items/items_config.py); la flecha
es la de game/core/edge_marker.py. Un cofre a la vista no tiene flecha.
"""

import math
from collections.abc import Sequence

from game.core.camera import Camera
from game.core.edge_marker import EdgeMarker, distance_outside, edge_marker
from game.items import items_config
from game.items.chests import Chest


def chest_marker(
    chests: Sequence[Chest], camera: Camera, player: tuple[float, float]
) -> EdgeMarker | None:
    """La flecha al cofre más cercano al jugador entre los que están fuera de la pantalla."""
    view = (camera.view_w, camera.view_h)
    best: tuple[float, Chest, float, float, float] | None = None
    for c in chests:
        sx, sy = camera.world_to_screen(c.x, c.y)
        out = distance_outside(sx, sy, view)
        if out <= c.radius:
            continue  # a la vista: no hace falta señalarlo
        d = math.hypot(c.x - player[0], c.y - player[1])
        if best is None or d < best[0]:
            best = (d, c, sx, sy, out)
    if best is None:
        return None
    _, _, sx, sy, out = best
    px, py = camera.world_to_screen(*player)
    return edge_marker((px, py), (sx, sy), view, out, items_config.CHEST_MARKER)
