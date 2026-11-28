"""Jugador: posición y movimiento. Sin dibujado."""

import math


class Player:
    def __init__(self, x: float, y: float, speed: float, radius: float):
        self.x = x
        self.y = y
        self.speed = speed
        self.radius = radius

    def move(self, direction: tuple[float, float], dt: float, map_w: float, map_h: float) -> None:
        dx, dy = direction
        length = math.hypot(dx, dy)
        if length > 0:
            step = self.speed * dt / length
            self.x += dx * step
            self.y += dy * step
        self.x = min(max(self.x, self.radius), map_w - self.radius)
        self.y = min(max(self.y, self.radius), map_h - self.radius)
