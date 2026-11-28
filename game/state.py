"""Estado del juego: lógica pura, sin dependencias de pantalla."""

import random

from game import config
from game.camera import Camera
from game.enemy import Enemy, separate
from game.player import Player
from game.spawner import Spawner, spawn_position


class GameState:
    def __init__(self, seed: int | None = None):
        self.running = True
        self.rng = random.Random(seed)
        self.map_w = config.MAP_WIDTH
        self.map_h = config.MAP_HEIGHT
        self.camera = Camera(config.SCREEN_WIDTH, config.SCREEN_HEIGHT, self.map_w, self.map_h)
        self.restart()

    def restart(self) -> None:
        self.elapsed = 0.0
        self.frames = 0
        self.game_over = False
        self.player = Player(
            self.map_w / 2, self.map_h / 2, config.PLAYER_SPEED, config.PLAYER_RADIUS,
            max_hp=config.PLAYER_MAX_HP, invulnerability=config.PLAYER_INVULNERABILITY,
        )
        self.enemies: list[Enemy] = []
        self.spawner = Spawner(config.ENEMY_SPAWN_INTERVAL)
        self.camera.follow(self.player.x, self.player.y)

    def update(self, dt: float, move: tuple[float, float] = (0, 0)) -> None:
        if dt < 0:
            raise ValueError(f"dt no puede ser negativo: {dt}")
        dt = min(dt, config.MAX_DT)
        self.frames += 1
        if self.game_over:
            return
        self.elapsed += dt

        p = self.player
        p.tick(dt)
        p.move(move, dt, self.map_w, self.map_h)
        self.camera.follow(p.x, p.y)

        for _ in range(self.spawner.due(dt)):
            self.spawn_enemy()

        for e in self.enemies:
            e.chase(p.x, p.y, dt)
        separate(self.enemies, config.SEPARATION_STRENGTH)

        for e in self.enemies:
            if e.touches(p.x, p.y, p.radius) and p.take_damage(e.damage):
                break  # un golpe por ventana de invulnerabilidad

        if not p.alive:
            self.game_over = True

    def spawn_enemy(self) -> Enemy | None:
        if len(self.enemies) >= config.MAX_ENEMIES:
            return None
        cam = self.camera
        x, y = spawn_position(
            (cam.x, cam.y, cam.view_w, cam.view_h), config.ENEMY_SPAWN_MARGIN,
            config.ENEMY_RADIUS, self.map_w, self.map_h, self.rng,
        )
        enemy = Enemy(x, y, config.ENEMY_SPEED, config.ENEMY_RADIUS, config.ENEMY_CONTACT_DAMAGE)
        self.enemies.append(enemy)
        return enemy

    def quit(self) -> None:
        self.running = False
