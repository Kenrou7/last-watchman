"""Estado del juego: lógica pura, sin dependencias de pantalla."""

from game import config
from game.camera import Camera
from game.player import Player


class GameState:
    def __init__(self):
        self.elapsed = 0.0
        self.frames = 0
        self.running = True
        self.map_w = config.MAP_WIDTH
        self.map_h = config.MAP_HEIGHT
        self.player = Player(
            self.map_w / 2, self.map_h / 2, config.PLAYER_SPEED, config.PLAYER_RADIUS
        )
        self.camera = Camera(config.SCREEN_WIDTH, config.SCREEN_HEIGHT, self.map_w, self.map_h)
        self.camera.follow(self.player.x, self.player.y)

    def update(self, dt: float, move: tuple[float, float] = (0, 0)) -> None:
        if dt < 0:
            raise ValueError(f"dt no puede ser negativo: {dt}")
        dt = min(dt, config.MAX_DT)
        self.elapsed += dt
        self.frames += 1
        self.player.move(move, dt, self.map_w, self.map_h)
        self.camera.follow(self.player.x, self.player.y)

    def quit(self) -> None:
        self.running = False
