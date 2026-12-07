"""Dibujado de la pelea contra el jefe: avisos y efectos de sus patrones, y el aviso de entrada.

Los peligros se dibujan después de la luz, como los avisos de disparo: se ven
siempre (docs/estetica.md). Todo está pre-renderizado en el `SpriteBank`; por
frame solo se blitean unos pocos círculos y tramos de línea. El indicador de
dónde está el jefe (game/bosses/marker.py) también: flecha y aura se arman una vez
por jefe y las rotaciones de la flecha, una vez por ángulo cuantizado.
"""

import math
from collections.abc import Iterable, Iterator

import pygame

from game.bosses import boss_config
from game.bosses.fight import BossFight
from game.bosses.marker import EdgeMarker, Marker
from game.bosses.patterns import Hazard
from game.render import palette as pal
from game.render.art.bosses import boss_arrow, boss_aura, marker_color
from game.render.sprites import Sprite, SpriteBank

DOT_SPACING = 0.9  # separación entre tramos de una línea, en radios del tramo
MIN_DOT_STEP = 8.0  # px: las líneas finas no se llenan de sprites


def hazard_sprites(
    hazards: Iterable[Hazard], bank: SpriteBank, cx: float, cy: float
) -> Iterator[tuple[Sprite, float, float, bool]]:
    """Cada círculo o tramo de línea de los peligros, en pantalla (cámara en cx, cy)."""
    for h in hazards:
        x, y = h.x - cx, h.y - cy
        if h.length == 0:
            yield bank.hazard(h.radius, True, h.warning), x, y, False
            continue
        dot = bank.hazard(h.radius, False, h.warning)
        step = max(MIN_DOT_STEP, h.radius * DOT_SPACING)
        ux, uy = math.cos(h.angle), math.sin(h.angle)
        for i in range(int(h.length // step) + 1):
            d = i * step
            yield dot, x + ux * d, y + uy * d, False


def draw_boss_intro(screen: pygame.Surface, fight: BossFight, font: pygame.font.Font) -> None:
    """Título del jefe ("Nivel 50 · Super jefe: …") en el centro, mientras dura la entrada."""
    if fight.intro_left <= 0:
        return
    w, h = screen.get_size()
    title = font.render(fight.spec.title, True, pal.CURSE)
    screen.blit(title, title.get_rect(center=(w // 2, h // 5)))  # debajo de la barra


class BossMarkerRenderer:
    """Dibuja el indicador del jefe. Por frame: elegir la imagen, su opacidad y blitear."""

    def __init__(self) -> None:
        self._level: int | None = None  # jefe para el que están armadas las imágenes
        self._arrow = pygame.Surface((0, 0))
        self._aura = pygame.Surface((0, 0))
        self._rotated: dict[int, pygame.Surface] = {}

    def draw(self, screen: pygame.Surface, fight: BossFight | None, marker: Marker | None) -> None:
        if fight is None or marker is None:
            return
        self._prepare(fight)
        surf = self._arrow_at(marker.angle_index) if isinstance(marker, EdgeMarker) else self._aura
        surf.set_alpha(marker.alpha)
        screen.blit(surf, surf.get_rect(center=(round(marker.x), round(marker.y))))

    def _prepare(self, fight: BossFight) -> None:
        spec = fight.spec
        if spec.level == self._level:
            return
        color = marker_color(spec)
        self._level = spec.level
        self._arrow = _ready(boss_arrow(boss_config.BOSS_MARKER_SIZE, color))
        self._aura = _ready(boss_aura(spec.radius, color))
        self._rotated.clear()

    def _arrow_at(self, index: int) -> pygame.Surface:
        surf = self._rotated.get(index)
        if surf is None:
            degrees = index * 360 / boss_config.BOSS_MARKER_ANGLES
            # rotate gira antihorario; el ángulo del indicador crece horario (y hacia abajo).
            surf = self._rotated[index] = _ready(pygame.transform.rotate(self._arrow, -degrees))
        return surf


def _ready(surf: pygame.Surface) -> pygame.Surface:
    return surf.convert_alpha() if pygame.display.get_surface() is not None else surf
