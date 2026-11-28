"""Estado del juego: lógica pura, sin dependencias de pantalla."""

import random

from game import config
from game.camera import Camera
from game.enemy import Enemy, separate
from game.player import Player
from game.spawner import Spawner, spawn_position
from game.xp import Experience, Gem, log_level_up, merge_gems, update_gems
from game.upgrades import Modifiers, apply_upgrade, roll_offer
from game.weapons import Projectile, Weapon, create_weapon, resolve_hits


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
        self.weapons: list[Weapon] = [create_weapon(config.STARTING_WEAPON)]
        self.projectiles: list[Projectile] = []
        self.kills = 0
        self.gems: list[Gem] = []
        self.experience = Experience(config.XP_BASE, config.XP_EXPONENT)
        self.experience.on_level_up.append(log_level_up)
        self.experience.on_level_up.append(self._queue_level_up)
        self.mods = Modifiers()
        self.upgrade_levels: dict[str, int] = {}
        self.pending_choices = 0
        self.offer: list[str] | None = None  # mejoras en pantalla; mientras haya, el juego está pausado
        self.selected = 0
        self.spawner = Spawner(config.ENEMY_SPAWN_INTERVAL)
        self.camera.follow(self.player.x, self.player.y)

    def update(self, dt: float, move: tuple[float, float] = (0, 0)) -> None:
        if dt < 0:
            raise ValueError(f"dt no puede ser negativo: {dt}")
        dt = min(dt, config.MAX_DT)
        self.frames += 1
        if self.game_over or self.choosing:
            return
        self.elapsed += dt

        p = self.player
        p.tick(dt)
        p.move(move, dt, self.map_w, self.map_h)
        self.camera.follow(p.x, p.y)

        for _ in range(self.spawner.due(dt)):
            self.spawn_enemy()

        for e in self.enemies:
            e.tick(dt)
            e.chase(p.x, p.y, dt)
        separate(self.enemies, config.SEPARATION_STRENGTH)

        self._update_combat(dt)
        self._update_gems(dt)

        for e in self.enemies:
            if e.touches(p.x, p.y, p.radius) and p.take_damage(e.damage):
                break  # un golpe por ventana de invulnerabilidad

        if not p.alive:
            self.game_over = True
        elif self.pending_choices and self.offer is None:
            self._next_offer()

    # --- Mejoras al subir de nivel -------------------------------------------

    @property
    def choosing(self) -> bool:
        return self.offer is not None

    def _queue_level_up(self, level: int) -> None:
        self.pending_choices += 1

    def _next_offer(self) -> None:
        while self.pending_choices > 0:
            offer = roll_offer(self.rng, self.upgrade_levels, config.UPGRADE_CHOICES)
            if offer:
                self.offer, self.selected = offer, 0
                return
            self.pending_choices -= 1  # todo al máximo: no hay nada para elegir
        self.offer = None

    def move_selection(self, delta: int) -> None:
        if self.offer:
            self.selected = (self.selected + delta) % len(self.offer)

    def choose(self, index: int) -> None:
        if self.offer is None:
            raise RuntimeError("No hay mejoras para elegir")
        if not 0 <= index < len(self.offer):
            return  # tecla 3 con solo 2 opciones, por ejemplo
        apply_upgrade(self.offer[index], self.player, self.mods, self.upgrade_levels)
        self.pending_choices -= 1
        self.offer = None
        self._next_offer()

    def _update_combat(self, dt: float) -> None:
        p = self.player
        for weapon in self.weapons:
            for proj in weapon.update(dt, p, self.enemies, self.mods):
                if len(self.projectiles) < config.MAX_PROJECTILES:
                    self.projectiles.append(proj)
        for proj in self.projectiles:
            proj.update(dt)
        resolve_hits(self.projectiles, self.enemies)
        self.projectiles = [pr for pr in self.projectiles if pr.alive]

        alive = []
        for e in self.enemies:
            if e.alive:
                alive.append(e)
            else:
                self.kills += 1
                self.gems.append(Gem(e.x, e.y, config.GEM_XP_VALUE, config.GEM_RADIUS))
        self.enemies = alive

    def _update_gems(self, dt: float) -> None:
        p = self.player
        self.gems = merge_gems(self.gems, config.MAX_GEMS)
        self.gems, xp = update_gems(self.gems, p.x, p.y, p.radius,
                                    config.PICKUP_RADIUS * self.mods.pickup_mult,
                                    config.GEM_ATTRACT_SPEED, dt)
        if xp:
            self.experience.add(xp)

    def spawn_enemy(self) -> Enemy | None:
        if len(self.enemies) >= config.MAX_ENEMIES:
            return None
        cam = self.camera
        x, y = spawn_position(
            (cam.x, cam.y, cam.view_w, cam.view_h), config.ENEMY_SPAWN_MARGIN,
            config.ENEMY_RADIUS, self.map_w, self.map_h, self.rng,
        )
        enemy = Enemy(x, y, config.ENEMY_SPEED, config.ENEMY_RADIUS, config.ENEMY_CONTACT_DAMAGE,
                      hp=config.ENEMY_HP, flash_time=config.HIT_FLASH_TIME)
        self.enemies.append(enemy)
        return enemy

    def quit(self) -> None:
        self.running = False
