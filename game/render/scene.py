"""Cuentas del dibujado del escenario, sin pygame: qué tiles de suelo se ven y dónde
va la luz del farol. Separado del render para poder testearlo sin pantalla.
"""

import math
from dataclasses import dataclass

Rect = tuple[int, int, int, int]  # x, y, ancho, alto


@dataclass(frozen=True)
class TileBlit:
    """Un tile de suelo a dibujar: cuál, dónde en pantalla y cuánto (recortado al mapa)."""

    variant: int
    dest: tuple[int, int]
    size: tuple[int, int]


def tile_variant(tx: int, ty: int, variants: int) -> int:
    """Variante fija para el tile (tx, ty): siempre la misma, pero sin patrón visible."""
    return ((tx * 73856093) ^ (ty * 19349663)) % variants


def visible_tiles(  # noqa: PLR0913, PLR0917 - vista (cámara y tamaño), mapa y tiles
    cam_x: float,
    cam_y: float,
    view: tuple[int, int],
    map_size: tuple[int, int],
    tile: int,
    variants: int,
) -> list[TileBlit]:
    """Tiles que tocan la vista. Los del borde del mapa se recortan para no salirse."""
    ox, oy = math.floor(cam_x), math.floor(cam_y)
    (view_w, view_h), (map_w, map_h) = view, map_size
    first_x, first_y = max(0, ox // tile), max(0, oy // tile)
    last_x = min(math.ceil((ox + view_w) / tile), math.ceil(map_w / tile))
    last_y = min(math.ceil((oy + view_h) / tile), math.ceil(map_h / tile))
    return [
        TileBlit(
            tile_variant(tx, ty, variants),
            (tx * tile - ox, ty * tile - oy),
            (min(tile, map_w - tx * tile), min(tile, map_h - ty * tile)),
        )
        for ty in range(first_y, last_y)
        for tx in range(first_x, last_x)
    ]


def light_layout(
    center: tuple[float, float], view: tuple[int, int], light: tuple[int, int]
) -> tuple[tuple[int, int], list[Rect]]:
    """Dónde va la superficie de luz centrada en el farol y qué franjas de la vista no cubre.

    La luz mide como la pantalla: con el jugador al centro la cubre justo. Cerca
    del borde del mapa la cámara se frena y el jugador se corre; las franjas que
    quedan sin cubrir se oscurecen aparte con el color de la niebla.
    """
    (view_w, view_h), (light_w, light_h) = view, light
    x, y = round(center[0]) - light_w // 2, round(center[1]) - light_h // 2
    left, top = max(0, x), max(0, y)
    right, bottom = min(view_w, x + light_w), min(view_h, y + light_h)
    if left >= right or top >= bottom:  # la luz no toca la vista
        return (x, y), [(0, 0, view_w, view_h)]
    strips = [
        (0, 0, view_w, top),
        (0, bottom, view_w, view_h - bottom),
        (0, top, left, bottom - top),
        (right, top, view_w - right, bottom - top),
    ]
    return (x, y), [s for s in strips if s[2] > 0 and s[3] > 0]
