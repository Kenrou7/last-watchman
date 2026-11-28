"""Cámara: centra la vista en un objetivo sin mostrar fuera del mapa."""


class Camera:
    def __init__(self, view_w: int, view_h: int, map_w: int, map_h: int):
        self.view_w = view_w
        self.view_h = view_h
        self.map_w = map_w
        self.map_h = map_h
        self.x = 0.0  # esquina superior izquierda de la vista, en coords del mundo
        self.y = 0.0

    def follow(self, target_x: float, target_y: float) -> None:
        self.x = self._clamp(target_x - self.view_w / 2, self.map_w - self.view_w)
        self.y = self._clamp(target_y - self.view_h / 2, self.map_h - self.view_h)

    @staticmethod
    def _clamp(value: float, max_value: float) -> float:
        if max_value <= 0:  # mapa más chico que la vista: centrarlo
            return max_value / 2
        return min(max(value, 0.0), max_value)

    def world_to_screen(self, x: float, y: float) -> tuple[float, float]:
        return x - self.x, y - self.y
