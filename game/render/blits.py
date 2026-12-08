"""Bliteo en tanda de sprites ya pre-renderizados: lo comparten las capas del mundo."""

from collections.abc import Iterable

import pygame

from game.render.sprites import Sprite

Blits = list[tuple[pygame.Surface, tuple[int, int]]]
Placed = tuple[Sprite, float, float, bool]  # sprite, x e y en pantalla, parpadeo


def sprite_blits(placed: Iterable[Placed], w: int, h: int) -> Blits:
    """(imagen, esquina) de cada sprite centrado en (x, y) que toca la pantalla de w×h.

    Recibe (sprite, x, y, parpadeo) ya en coordenadas de pantalla. Es el bucle
    más caliente del dibujado (cientos por frame): sin llamadas de más adentro.
    """
    out: Blits = []
    append = out.append
    for sprite, x, y, flash in placed:
        hw, hh = sprite.half_w, sprite.half_h
        if -hw <= x <= w + hw and -hh <= y <= h + hh:
            append((sprite.flash if flash else sprite.image, (round(x) - hw, round(y) - hh)))
    return out
