"""Estado del juego: lógica pura, sin dependencias de pantalla."""

import math
import random

from game import config, wave_defs
from game.camera import Camera
from game.enemy import Enemy, separate
from game.enemy_defs import ENEMY_DEFS
from game.loot import Coin, roll_coins, scatter_coins
from game.player import Player
from game.spawner import Spawner, spawn_position
from game.upgrades import Modifiers, apply_upgrade, roll_offer
from game.waves import pick_enemy_kind, wave_at
from game.weapons import Projectile, Weapon, create_weapon, resolve_hits
from game.xp import Experience, Gem, log_level_up, merge_gems, update_gems


class GameState:
    def __init__(self, seed: int | None = None):
        self.running = True
        self.rng = random.Random(seed)
        self.map_w = config.MAP_WIDTH
        self.map_h = config.MAP_HEIGHT
        self.camera = Camera(config.SCREEN_WIDTH, config.SCREEN_HEIGHT, self.map_w, self.map_h)
        self.total_coins = 0  # acumulado entre partidas (en memoria; la carta 10 lo persiste)
        self.restart()

    def restart(self) -> None:
        self.elapsed = 0.0
        self.frames = 0
        self.game_over = False
        self.player = Player(
            self.map_w / 2,
            self.map_h / 2,
            config.PLAYER_SPEED,
            config.PLAYER_RADIUS,
            max_hp=config.PLAYER_MAX_HP,
            invulnerability=config.PLAYER_INVULNERABILITY,
        )
        self.enemies: list[Enemy] = []
        self.weapons: list[Weapon] = [create_weapon(config.STARTING_WEAPON)]
        self.projectiles: list[Projectile] = []
        self.kills = 0
        self.gems: list[Gem] = []
        self.coins: list[Coin] = []
        self.run_coins = 0
        self.experience = Experience(config.XP_BASE, config.XP_EXPONENT)
        self.experience.on_level_up.append(log_level_up)
        self.experience.on_level_up.append(self._queue_level_up)
        self.mods = Modifiers()
        self.upgrade_levels: dict[str, int] = {}
        self.pending_choices = 0
        self.offer: list[str] | None = (
            None  # mejoras en pantalla; mientras haya, el juego está pausado
        )
        self.selected = 0
        self.wave = wave_at(0)
        self.spawner = Spawner(self.wave["spawn_interval"])
        self.boss: Enemy | None = None
        self.boss_spawned = False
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

        self.wave = wave_at(self.elapsed)
        self.spawner.interval = self.wave["spawn_interval"]
        for _ in range(self.spawner.due(dt)):
            self.spawn_enemy()
        if not self.boss_spawned and self.elapsed >= wave_defs.BOSS_TIME:
            self.spawn_enemy(wave_defs.BOSS_ID)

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
            self._end_run()
        elif self.pending_choices and self.offer is None:
            self._next_offer()

    def _end_run(self) -> None:
        self.game_over = True
        self.total_coins += self.run_coins

    def summary(self) -> dict:
        """Estadísticas de la partida para la pantalla de Game over."""
        return {
            "time": self.elapsed,
            "level": self.experience.level,
            "kills": self.kills,
            "coins": self.run_coins,
        }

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
                self._drop_gems(e)
        self.enemies = alive
        if self.boss is not None and not self.boss.alive:
            self.boss = None

    def _drop_gems(self, e: Enemy) -> None:
        d = ENEMY_DEFS[e.kind]
        if "death_gems" in d:  # jefe: lluvia de gemas en anillo
            n = d["death_gems"]
            for i in range(n):
                angle = 2 * math.pi * i / n
                dist = e.radius * (0.5 + (i % 3) * 0.4)
                self.gems.append(
                    Gem(
                        e.x + math.cos(angle) * dist,
                        e.y + math.sin(angle) * dist,
                        d["death_gem_value"],
                        config.GEM_RADIUS,
                    )
                )
        elif e.xp > 0:
            self.gems.append(Gem(e.x, e.y, e.xp, config.GEM_RADIUS))
        amount = roll_coins(d, self.rng)
        if amount:
            self.coins.extend(scatter_coins(e.x, e.y, amount, e.radius, config.COIN_RADIUS))

    def _update_gems(self, dt: float) -> None:
        p = self.player
        self.gems = merge_gems(self.gems, config.MAX_GEMS)
        self.gems, xp = update_gems(
            self.gems,
            p.x,
            p.y,
            p.radius,
            config.PICKUP_RADIUS * self.mods.pickup_mult,
            config.GEM_ATTRACT_SPEED,
            dt,
        )
        if xp:
            self.experience.add(xp)
        self.coins = merge_gems(self.coins, config.MAX_COINS)
        self.coins, got = update_gems(
            self.coins,
            p.x,
            p.y,
            p.radius,
            config.PICKUP_RADIUS * self.mods.pickup_mult,
            config.GEM_ATTRACT_SPEED,
            dt,
        )
        self.run_coins += got

    def spawn_enemy(self, kind: str | None = None) -> Enemy | None:
        """Hace aparecer un enemigo fuera de la vista. Sin `kind`, sale de la oleada actual."""
        if kind is None:
            kind = pick_enemy_kind(self.wave["weights"], self.rng)
        d = ENEMY_DEFS[kind]
        is_boss = d.get("is_boss", False)
        if not is_boss and sum(1 for e in self.enemies if e is not self.boss) >= config.MAX_ENEMIES:
            return None
        cam = self.camera
        x, y = spawn_position(
            (cam.x, cam.y, cam.view_w, cam.view_h),
            config.ENEMY_SPAWN_MARGIN,
            d["radius"],
            self.map_w,
            self.map_h,
            self.rng,
        )
        hp = d["hp"] if is_boss else d["hp"] * self.wave["hp_mult"]
        enemy = Enemy(
            x,
            y,
            d["speed"],
            d["radius"],
            d["damage"],
            hp=hp,
            flash_time=config.HIT_FLASH_TIME,
            kind=kind,
            xp=d["xp"],
        )
        self.enemies.append(enemy)
        if is_boss:
            self.boss = enemy
            self.boss_spawned = True
        return enemy

    def quit(self) -> None:
        self.running = False
