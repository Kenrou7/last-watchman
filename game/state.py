"""Estado del juego: coordina los sistemas en cada frame. Lógica pura, sin pantalla.

Cada sistema vive en su módulo: combate (combat.py), botín (loot.py),
recogibles (pickups.py), mejoras (level_up.py), nivel de juego
(game_level.py), aparición (spawner.py / waves.py), tienda permanente
(shop.py, guardada con save.py) y menús (menu.py). Acá solo se guarda el
estado de la partida y se llama a cada uno.
"""

import random
from functools import partial

from game import config, wave_defs
from game.camera import Camera
from game.combat import contact_damage, split_dead, update_projectiles
from game.enemy import Enemy, separate
from game.enemy_attacks import update_attacks, update_enemy_projectiles
from game.enemy_defs import ENEMY_DEFS
from game.enemy_movement import MoveContext, approach_direction, move_enemies
from game.game_level import GameLevel
from game.level_up import LevelUpChoices
from game.loot import Coin, drop_gems, roll_coins, scatter_coins
from game.menu import MenuOption, PauseOption, Screen, Selection
from game.navigation import FlowField, clear_line
from game.obstacle_gen import generate as generate_obstacles
from game.obstacles import ObstacleMap
from game.pickups import collect_pickups
from game.player import Player
from game.save import MemoryStorage, SaveStore
from game.shop import apply_permanent, buy
from game.shop_defs import SHOP_DEFS
from game.spawner import Spawner, build_enemy, spawn_position
from game.waves import pick_enemy_kind
from game.weapons import Projectile, Weapon, create_weapon
from game.xp import Experience, Gem, log_level_up


class GameState:
    def __init__(self, seed: int | None = None, store: SaveStore | None = None):
        """Arranca jugando (tests); el juego llama a `show_menu()` al abrir.

        Sin `store`, el guardado vive solo en memoria (tests).
        """
        self.running = True
        self.rng = random.Random(seed)
        self.map_w = config.MAP_WIDTH
        self.map_h = config.MAP_HEIGHT
        self.camera = Camera(config.SCREEN_WIDTH, config.SCREEN_HEIGHT, self.map_w, self.map_h)
        self.store = store if store is not None else SaveStore(MemoryStorage())
        self.profile = self.store.load()  # monedas y mejoras permanentes entre partidas
        self.shop = Selection(list(SHOP_DEFS))
        self.main_menu = Selection(list(MenuOption))
        self.pause_menu = Selection(list(PauseOption))
        self.restart()

    def restart(self) -> None:
        """Empieza una partida nueva."""
        self.screen = Screen.PLAYING
        self.paused = False
        self.elapsed = 0.0  # solo estadística: la dificultad la da el nivel de juego
        self.frames = 0
        self.player = Player(
            self.map_w / 2,
            self.map_h / 2,
            config.PLAYER_SPEED,
            config.PLAYER_RADIUS,
            max_hp=config.PLAYER_MAX_HP,
            invulnerability=config.PLAYER_INVULNERABILITY,
        )
        self.set_obstacles(
            generate_obstacles(self.map_w, self.map_h, (self.player.x, self.player.y), self.rng)
        )
        self.enemies: list[Enemy] = []
        self.spawned = 0  # enemigos aparecidos en la partida: reparte los ángulos de rodeo
        self.weapons: list[Weapon] = [create_weapon(config.STARTING_WEAPON)]
        self.projectiles: list[Projectile] = []
        self.enemy_projectiles: list[Projectile] = []
        self.kills = 0
        self.gems: list[Gem] = []
        self.coins: list[Coin] = []
        self.run_coins = 0
        self.upgrades = LevelUpChoices(self.rng)
        apply_permanent(self.profile, self.player, self.upgrades.mods)
        self.experience = Experience(config.XP_BASE, config.XP_EXPONENT)
        self.experience.on_level_up.append(log_level_up)
        self.experience.on_level_up.append(self.upgrades.queue)
        self.game_level = GameLevel()
        self.spawner = Spawner(self.game_level.wave.spawn_interval)
        self.boss: Enemy | None = None
        self.camera.follow(self.player.x, self.player.y)

    def set_obstacles(self, obstacles: ObstacleMap) -> None:
        """Cambia los obstáculos de la partida (tests: mapa vacío o armado a mano)."""
        self.obstacles = obstacles
        self.flow = FlowField(obstacles)
        self.sees = partial(clear_line, obstacles)

    def update(self, dt: float, move: tuple[float, float] = (0, 0)) -> None:
        if dt < 0:
            raise ValueError(f"dt no puede ser negativo: {dt}")
        dt = min(dt, config.MAX_DT)
        self.frames += 1
        if self.screen is not Screen.PLAYING or self.paused or self.choosing:
            return
        self.elapsed += dt

        p = self.player
        p.tick(dt)
        start = p.x, p.y
        p.move(move, dt, self.map_w, self.map_h)
        p.x, p.y = self.obstacles.push_out(p.x, p.y, p.radius)
        velocity = ((p.x - start[0]) / dt, (p.y - start[1]) / dt) if dt > 0 else (0.0, 0.0)
        self.camera.follow(p.x, p.y)
        self.flow.update(p.x, p.y, dt)

        self._update_spawns(dt)
        for e in self.enemies:
            e.tick(dt)
        ctx = MoveContext((p.x, p.y), velocity, self.flow.waypoint, self.sees, self.obstacles)
        move_enemies(self.enemies, ctx, dt)
        separate(self.enemies, config.SEPARATION_STRENGTH)
        self.obstacles.push_bodies(self.enemies)

        self._update_combat(dt)
        self._update_enemy_attacks(dt)
        self._update_pickups(dt)
        contact_damage(self.enemies, p)

        if not p.alive:
            self._end_run()
        elif not self.choosing:
            self.upgrades.next_offer()

    def _end_run(self) -> None:
        self.screen = Screen.GAME_OVER
        self._bank_run_coins()

    def _bank_run_coins(self) -> None:
        self.profile.coins += self.run_coins
        self.store.save(self.profile)

    @property
    def total_coins(self) -> int:
        return self.profile.coins

    def buy_permanent(self, item_id: str) -> bool:
        """Compra en la tienda y guarda. False si no alcanzan las monedas."""
        bought = buy(self.profile, item_id)
        if bought:
            self.store.save(self.profile)
        return bought

    def summary(self) -> dict:
        """Estadísticas de la partida para la pantalla de Game over."""
        return {
            "time": self.elapsed,
            "level": self.experience.level,
            "game_level": self.game_level.level,
            "kills": self.kills,
            "coins": self.run_coins,
        }

    # --- Pantallas y pausa ---------------------------------------------------

    @property
    def game_over(self) -> bool:
        return self.screen is Screen.GAME_OVER

    def show_menu(self) -> None:
        self.screen = Screen.MENU
        self.main_menu.reset()

    def open_shop(self) -> None:
        self.screen = Screen.SHOP
        self.shop.reset()

    def toggle_pause(self) -> None:
        """Solo se pausa jugando y fuera de la elección de mejoras (que ya congela)."""
        if self.screen is Screen.PLAYING and not self.choosing:
            self.paused = not self.paused
            self.pause_menu.reset()

    def abandon_run(self) -> None:
        """Volver al menú a mitad de partida: las monedas juntadas se guardan igual."""
        if self.screen is Screen.PLAYING:
            self._bank_run_coins()
            self.paused = False
            self.show_menu()

    # --- Mejoras al subir de nivel -------------------------------------------

    @property
    def choosing(self) -> bool:
        return self.upgrades.choosing

    def move_selection(self, delta: int) -> None:
        self.upgrades.move_selection(delta)

    def choose(self, index: int) -> None:
        self.run_coins += self.upgrades.choose(index, self.player)

    # --- Sistemas --------------------------------------------------------------

    def _update_combat(self, dt: float) -> None:
        self.projectiles = update_projectiles(
            self.weapons,
            self.player,
            self.enemies,
            self.upgrades.mods,
            self.projectiles,
            dt,
            self.obstacles,
        )
        self.enemies, dead = split_dead(self.enemies)
        for e in dead:
            self.kills += 1
            self.game_level.on_kill(e is self.boss)
            self._drop_loot(e)
        if self.boss is not None and not self.boss.alive:
            self.boss = None

    def _update_enemy_attacks(self, dt: float) -> None:
        self.enemy_projectiles = update_enemy_projectiles(
            self.enemy_projectiles, self.player, self.obstacles, dt
        )
        update_attacks(
            self.enemies,
            self.player,
            self.sees,
            self.enemy_projectiles,
            dt,
            config.MAX_ENEMY_PROJECTILES,
        )

    def _drop_loot(self, e: Enemy) -> None:
        d = ENEMY_DEFS[e.kind]
        gems = drop_gems(e, d, config.GEM_RADIUS)
        amount = roll_coins(d, self.rng)
        coins = scatter_coins(e.x, e.y, amount, e.radius, config.COIN_RADIUS) if amount else []
        self.obstacles.settle(gems)
        self.obstacles.settle(coins)
        self.gems.extend(gems)
        self.coins.extend(coins)

    def _update_pickups(self, dt: float) -> None:
        radius = config.PICKUP_RADIUS * self.upgrades.mods.pickup_mult
        speed = config.GEM_ATTRACT_SPEED
        self.gems, xp = collect_pickups(self.gems, config.MAX_GEMS, self.player, radius, speed, dt)
        if xp:
            self.experience.add(xp)
        self.coins, got = collect_pickups(
            self.coins, config.MAX_COINS, self.player, radius, speed, dt
        )
        self.run_coins += got
        # La atracción no mira muros: si una quedó enterrada, sale al lugar libre más cercano.
        self.obstacles.settle_buried(self.gems)
        self.obstacles.settle_buried(self.coins)

    def _update_spawns(self, dt: float) -> None:
        self.spawner.interval = self.game_level.wave.spawn_interval
        for _ in range(self.spawner.due(dt)):
            self.spawn_enemy()
        if self.game_level.boss_level and self.boss is None:
            self.spawn_enemy(wave_defs.BOSS_ID)  # gancho de la carta 22: jefe placeholder

    def spawn_enemy(self, kind: str | None = None) -> Enemy | None:
        """Hace aparecer un enemigo fuera de la vista. Sin `kind`, sale de la oleada actual."""
        if kind is None:
            kind = pick_enemy_kind(self.game_level.wave.weights, self.rng)
        d = ENEMY_DEFS[kind]
        if (
            not d.is_boss
            and sum(1 for e in self.enemies if e is not self.boss) >= config.MAX_ENEMIES
        ):
            return None
        cam = self.camera
        x, y = spawn_position(
            (cam.x, cam.y, cam.view_w, cam.view_h),
            config.ENEMY_SPAWN_MARGIN,
            d.radius,
            self.map_w,
            self.map_h,
            self.rng,
        )
        x, y = self.obstacles.free_spot(x, y, d.radius)
        enemy = build_enemy(kind, x, y, self.game_level.scaling)
        enemy.approach_x, enemy.approach_y = approach_direction(self.spawned)
        self.spawned += 1
        self.enemies.append(enemy)
        if d.is_boss:
            self.boss = enemy
        return enemy

    def quit(self) -> None:
        self.running = False
