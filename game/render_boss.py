"""Dibujado de la pelea contra el jefe: avisos y efectos de sus patrones, y el aviso de entrada.

Los peligros se dibujan después de la luz, como los avisos de disparo: se ven
siempre (docs/estetica.md). Todo está pre-renderizado en el `SpriteBank`; por
frame solo se blitean unos pocos círculos y tramos de línea.
"""

import math
from collections.abc import Iterable, Iterator

import pygame

from game import palette as pal
from game.boss_fight import BossFight
from game.boss_patterns import Hazard
from game.sprites import Sprite, SpriteBank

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
