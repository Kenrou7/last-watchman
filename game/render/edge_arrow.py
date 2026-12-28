"""Flecha de borde pre-rotada: una imagen por ángulo cuantizado, armada la primera vez que se pide.

La comparten el indicador del jefe (game/render/boss.py) y el de los cofres
(game/render/consumables.py); la geometría está en game/core/edge_marker.py.
"""

import pygame

from game.core.edge_marker import EdgeMarker


def ready(surf: pygame.Surface) -> pygame.Surface:
    """Convertida al formato de la pantalla si hay una (blitea más rápido)."""
    return surf.convert_alpha() if pygame.display.get_surface() is not None else surf


class RotatedArrow:
    def __init__(self, angles: int) -> None:
        self.angles = angles
        self._arrow = pygame.Surface((0, 0))
        self._rotated: dict[int, pygame.Surface] = {}

    def set(self, arrow: pygame.Surface) -> None:
        """Cambia la flecha (apuntando a la derecha) y descarta las rotaciones armadas."""
        self._arrow = ready(arrow)
        self._rotated.clear()

    def at(self, index: int) -> pygame.Surface:
        surf = self._rotated.get(index)
        if surf is None:
            degrees = index * 360 / self.angles
            # rotate gira antihorario; el ángulo del indicador crece horario (y hacia abajo).
            surf = self._rotated[index] = ready(pygame.transform.rotate(self._arrow, -degrees))
        return surf

    def draw(self, screen: pygame.Surface, marker: EdgeMarker) -> None:
        surf = self.at(marker.angle_index)
        surf.set_alpha(marker.alpha)
        screen.blit(surf, surf.get_rect(center=(round(marker.x), round(marker.y))))
