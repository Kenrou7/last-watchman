"""Estado del juego: lógica pura, sin dependencias de pantalla."""


class GameState:
    def __init__(self):
        self.elapsed = 0.0
        self.frames = 0
        self.running = True

    def update(self, dt: float) -> None:
        if dt < 0:
            raise ValueError(f"dt no puede ser negativo: {dt}")
        self.elapsed += dt
        self.frames += 1

    def quit(self) -> None:
        self.running = False
