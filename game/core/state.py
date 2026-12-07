"""Estado del juego: coordina los sistemas en cada frame. Lógica pura, sin pantalla.

Cada sistema vive en su módulo: combate (combat.py), botín (loot.py),
recogibles (pickups.py), mejoras (level_up.py), nivel de juego
(game_level.py, level_break.py), horda y jefe (horde.py, boss_fight.py), tienda permanente
(shop.py, guardada con save.py), punto de guardado y progreso (progress.py),
habilidades (skills.py, skill_effects.py, skill_reward.py), historia de los jefes
(chronicle.py, blessings.py), intro y final (intro.py) y menús (menu.py).
Acá solo se guarda el estado de la partida y se llama a cada uno.
"""

import random
from functools import partial

from game import i18n
from game.bosses.fight import BossFight
from game.bosses.patterns import FightContext
from game.combat.combat import contact_damage, update_projectiles
from game.combat.hurt import HurtFeedback
from game.combat.weapons import Projectile, Weapon, create_weapon
from game.core import config
from game.core.camera import Camera
from game.core.debug import DebugState
from game.core.save import MemoryStorage, SaveStore
from game.entities.elites import drain
from game.entities.enemy import Enemy, separate
from game.entities.enemy_attacks import update_enemy_projectiles
from game.entities.enemy_movement import MoveContext
from game.entities.loot import Coin
from game.entities.pickups import collect_pickups
from game.entities.player import Player
from game.entities.player_motion import walk
from game.progression.blessings import Blessings
from game.progression.level_up import LevelUpChoices
from game.progression.progress import Checkpoint, restore, snapshot
from game.progression.shop import apply_level, apply_permanent, buy
from game.progression.shop_defs import SHOP_DEFS
from game.progression.xp import Experience, Gem, log_level_up
from game.skills.effects import SkillContext, SkillField
from game.skills.reward import SkillReward
from game.skills.slots import starting_slots
from game.story.chronicle import Chronicle, lanterns_lit, rewards_for
from game.story.intro import FINALE, Intro
from game.ui.menu import ConfirmOption, MenuOption, PauseOption, Screen, Selection
from game.ui.touch import TouchControls
from game.world.game_level import GameLevel
from game.world.horde import Horde
from game.world.level_break import LevelBreak
from game.world.navigation import FlowField, clear_line
from game.world.obstacle_gen import generate as generate_obstacles
from game.world.obstacles import ObstacleMap
from game.world.spawner import Spawner, spawn_position
from game.world.wave_defs import LEVEL_BREAK


class GameState:
    def __init__(
        self,
        seed: int | None = None,
        store: SaveStore | None = None,
        debug: DebugState | None = None,
    ):
        """Arranca jugando (tests); el juego llama a `show_menu()` al abrir.

        Sin `store`, el guardado vive solo en memoria (tests). Sin `debug`, el modo
        debug no se puede prender.
        """
        self.running = True
        self.debug = debug if debug is not None else DebugState()
        self.touch = TouchControls()  # celular: joystick y botones (game/ui/touch.py)
        self.rng = random.Random(seed)
        self.map_w = config.MAP_WIDTH
        self.map_h = config.MAP_HEIGHT
        self.camera = Camera(config.SCREEN_WIDTH, config.SCREEN_HEIGHT, self.map_w, self.map_h)
        self.store = store if store is not None else SaveStore(MemoryStorage())
        self.profile = self.store.load()  # monedas y mejoras permanentes entre partidas
        self.shop = Selection(list(SHOP_DEFS))
        self.main_menu = Selection(self._menu_options())
        self.confirm_menu = Selection(list(ConfirmOption))
        self.pause_menu = Selection(list(PauseOption))
        self.shop_in_run = False  # tienda abierta desde la pausa: al salir vuelve a la partida
        self.bosses_defeated = 0  # en toda la sesión: la música lo usa para la victoria
        self.intro = Intro()
        self.finale = Intro(FINALE)
        self.book = Selection([0])  # páginas del libro de guardia: se arma al abrirlo
        self.restart()

    def restart(self, game_level: int = 1) -> None:
        """Empieza una partida desde cero en ese nivel de juego (no toca el guardado)."""
        self.screen = Screen.PLAYING
        self.paused = False
        self.picking = False  # eligiendo mejoras pendientes desde la pausa
        self.restart_timer = 0.0  # s que faltan para reiniciar solo después de caer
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
        self.weapons: list[Weapon] = [create_weapon(config.STARTING_WEAPON)]
        self.projectiles: list[Projectile] = []
        self.enemy_projectiles: list[Projectile] = []
        self.kills = 0
        self.gems: list[Gem] = []
        self.coins: list[Coin] = []
        self.run_coins = 0  # juntadas y todavía sin depositar
        self.banked_coins = 0  # de esta partida, ya depositadas (al abrir la tienda en la pausa)
        self.skills = starting_slots()
        self.skill_field = SkillField()
        self.skill_reward = SkillReward(self.rng, self.skills)
        self.welcome_bosses: int | None = None  # bienvenida a las habilidades pendiente
        self.chronicle = Chronicle()  # animación, páginas y final de los jefes vencidos
        self.blessings = Blessings(self.rng)
        self.upgrades = LevelUpChoices(self.rng)
        apply_permanent(self.profile, self.player, self.upgrades.mods)
        self.experience = Experience(config.XP_BASE, config.XP_EXPONENT)
        self.experience.on_level_up.append(log_level_up)
        self.experience.on_level_up.append(self.upgrades.queue)
        self.experience.on_level_up.append(self.skill_reward.on_player_level)
        self.checkpoint_notice = 0.0  # s que queda el aviso "Punto de guardado"
        self.hurt = HurtFeedback()  # viñeta roja y golpe sonoro al recibir daño
        self.game_level = GameLevel(game_level)
        self.horde = Horde(self.rng, self.game_level.wave.spawn_interval)
        self.level_break = LevelBreak(LEVEL_BREAK)
        self.camera.follow(self.player.x, self.player.y)

    def set_obstacles(self, obstacles: ObstacleMap) -> None:
        """Cambia los obstáculos de la partida (tests: mapa vacío o armado a mano)."""
        self.obstacles = obstacles
        self.flow = FlowField(obstacles)
        self.sees = partial(clear_line, obstacles)

    def update(self, dt: float, move: tuple[float, float] = (0, 0)) -> None:
        if dt < 0:
            raise ValueError(f"dt no puede ser negativo: {dt}")
        # El tope va antes de la velocidad del modo debug: así x4 es x4 de verdad.
        dt = min(dt, config.MAX_DT) * self.debug.time_scale
        self.frames += 1
        if self.screen is Screen.INTRO:
            self._update_intro(dt)
        elif self.screen is Screen.FINALE:
            self._update_finale(dt)
        if self.game_over:
            self._tick_restart(dt)
            return
        if not self.in_play:
            return
        self.elapsed += dt
        self.checkpoint_notice = max(0.0, self.checkpoint_notice - dt)
        self.chronicle.tick(dt)

        p = self.player
        p.god = self.debug.invulnerable
        p.tick(dt)
        self.skills.tick(dt)
        start = p.x, p.y
        walk(p, move, dt, self.obstacles)
        velocity = ((p.x - start[0]) / dt, (p.y - start[1]) / dt) if dt > 0 else (0.0, 0.0)
        self.camera.follow(p.x, p.y)
        self.flow.update(p.x, p.y, dt)

        self.level_break.tick(dt)
        if not self.level_break.active:  # durante el corte no aparece nadie, ni el jefe
            self.horde.update_spawns(dt, self.game_level, self._spawn_point)
        self.horde.tick(dt)
        ctx = MoveContext((p.x, p.y), velocity, self.flow.waypoint, self.sees, self.obstacles)
        self.horde.move(ctx, dt)
        separate(self.enemies, config.SEPARATION_STRENGTH)
        self.obstacles.push_bodies(self.enemies)

        self._update_combat(dt)
        self._update_enemy_attacks(dt)
        self._update_pickups(dt)
        hitter = contact_damage(self.enemies, p)
        if hitter is not None:
            drain(hitter)
        self.hurt.update(dt, p)

        if not p.alive:
            self._end_run()
        else:
            self._next_story()

    def _next_story(self) -> None:
        """Después de la animación de victoria: las páginas del libro y, al final, el final.

        A diferencia de las recompensas (pendientes en la pausa), la historia se muestra sola.
        """
        if self.chronicle.animating or not self.in_play:
            return
        self.chronicle.next_page()
        self._next_finale()

    def _next_offer(self) -> None:
        """De a una: recompensa del jefe, bendición, mejora de nivel y subida de habilidad.

        Solo se llama eligiendo desde la pausa: subir de nivel no interrumpe la partida.
        """
        for offer in (
            self.skill_reward.next_offer,
            self.blessings.next_offer,
            self.upgrades.next_offer,
            self.skill_reward.next_level_offer,
        ):
            if self.choosing:
                return
            offer()

    def _end_run(self) -> None:
        """Cae el jugador: "Caíste" y, pasada la espera, sigue solo desde el punto de guardado."""
        self.screen = Screen.GAME_OVER
        self.restart_timer = config.RESTART_DELAY
        self._bank_run_coins()

    def _tick_restart(self, dt: float) -> None:
        self.restart_timer -= dt
        if self.restart_timer <= 0:
            self.continue_run()  # al caer se guardó el progreso, como en "Continuar"

    def _deposit_run_coins(self) -> None:
        self.profile.coins += self.run_coins
        self.banked_coins += self.run_coins
        self.run_coins = 0

    def _bank_run_coins(self) -> None:
        """Al morir o abandonar: deposita las monedas y guarda el progreso."""
        self._deposit_run_coins()
        self._save_progress()

    # --- Punto de guardado y progreso (game/progression/progress.py) -----------------------

    def _save_progress(self) -> None:
        self.profile.progress = snapshot(
            self.experience,
            self.upgrades,
            self.weapons,
            self.skills,
            self.skill_reward,
            self.blessings,
            self.welcome_bosses,
        )
        self.store.save(self.profile)

    def _on_boss_defeated(self, boss_level: int) -> None:
        self.bosses_defeated += 1
        self.profile.checkpoint = Checkpoint(boss_level)
        self.checkpoint_notice = config.CHECKPOINT_NOTICE_TIME
        self.skill_reward.queue()
        self._grant_story(boss_level)
        self._save_progress()

    # --- Historia de los jefes (game/story/chronicle.py) -------------------------------

    def _grant_story(self, boss_level: int) -> None:
        """Página (queda en el libro aunque no se llegue a leer), bendición y final."""
        rewards = rewards_for(boss_level)
        self.chronicle.on_boss(rewards)
        if rewards.page and boss_level not in self.profile.book:
            self.profile.book = tuple(sorted((*self.profile.book, boss_level)))
        if rewards.blessing:
            self.blessings.queue()
        if rewards.finale:
            self.profile.completed = True

    @property
    def lanterns(self) -> int:
        """Grandes faroles encendidos en la partida (por el último jefe vencido)."""
        cp = self.profile.checkpoint
        return 0 if cp is None else lanterns_lit(cp.boss_level)

    @property
    def reading(self) -> bool:
        """Una página del libro en pantalla: el juego espera."""
        return self.chronicle.reading

    def close_page(self) -> None:
        self.chronicle.close_page()

    def _next_finale(self) -> None:
        if self.chronicle.take_finale():
            self.screen = Screen.FINALE
            self.finale = Intro(FINALE)

    def skip_finale(self) -> None:
        self.finale.skip()
        self._update_finale(0.0)

    def _update_finale(self, dt: float) -> None:
        """Al terminar el final, la partida sigue: modo infinito."""
        self.finale.tick(dt)
        if self.finale.finished:
            self.screen = Screen.PLAYING

    def open_book(self) -> None:
        if self.profile.book:
            self.screen = Screen.BOOK
            self.book = Selection(list(self.profile.book))

    @property
    def has_progress(self) -> bool:
        return self.profile.progress is not None or self.profile.checkpoint is not None

    @property
    def continue_level(self) -> int:
        """Nivel de juego donde arranca "Continuar": el siguiente al último jefe vencido."""
        cp = self.profile.checkpoint
        return 1 if cp is None else cp.next_level

    def continue_run(self) -> None:
        """Arranca con todo el progreso guardado, vida llena y sin enemigos."""
        self.restart(self.continue_level)
        if self.profile.progress is not None:
            self.weapons = restore(
                self.profile.progress,
                self.player,
                self.experience,
                self.upgrades,
                self.skills,
                self.skill_reward,
                self.blessings,
            )
            self.welcome_bosses = self.profile.progress.welcome_bosses

    @property
    def welcoming(self) -> bool:
        """Pantalla de bienvenida a las habilidades (guardado de antes de que existieran)."""
        return self.welcome_bosses is not None

    def dismiss_welcome(self) -> None:
        """Cierra la bienvenida y guarda: no vuelve a aparecer."""
        if self.welcoming:
            self.welcome_bosses = None
            self._save_progress()

    def play(self) -> None:
        """Botón "Jugar" / "Partida nueva": con progreso guardado pide confirmación."""
        if self.has_progress:
            self.screen = Screen.CONFIRM_NEW
            self.confirm_menu.reset()
        else:
            self.restart(self.debug.play_level)

    def new_game(self) -> None:
        """Borra punto de guardado y progreso (no monedas ni tienda) y empieza de cero."""
        self.profile.clear_run()
        self.store.save(self.profile)
        self.restart(self.debug.play_level)

    def _menu_options(self) -> list[MenuOption]:
        options = [MenuOption.PLAY, MenuOption.SHOP, MenuOption.STORY]
        if self.profile.book:
            options.append(MenuOption.BOOK)
        options.append(MenuOption.LANGUAGE)
        return [MenuOption.CONTINUE, *options] if self.has_progress else options

    # --- Enemigos (game/world/horde.py) ----------------------------------------------

    @property
    def enemies(self) -> list[Enemy]:
        return self.horde.enemies

    @enemies.setter
    def enemies(self, enemies: list[Enemy]) -> None:
        self.horde.enemies = enemies

    @property
    def spawner(self) -> Spawner:
        return self.horde.spawner

    @property
    def boss_fight(self) -> BossFight | None:
        return self.horde.fight

    @property
    def boss(self) -> Enemy | None:
        return self.horde.boss

    def spawn_enemy(self, kind: str | None = None) -> Enemy | None:
        """Hace aparecer un enemigo fuera de la vista. Sin `kind`, sale de la oleada actual."""
        return self.horde.spawn(self.game_level, self._spawn_point, kind)

    def start_boss_fight(self) -> BossFight:
        """Hace aparecer al jefe del nivel actual fuera de la vista."""
        return self.horde.start_boss_fight(self.game_level.level, self._spawn_point)

    def _spawn_point(self, radius: float) -> tuple[float, float]:
        cam = self.camera
        x, y = spawn_position(
            (cam.x, cam.y, cam.view_w, cam.view_h),
            config.ENEMY_SPAWN_MARGIN,
            radius,
            self.map_w,
            self.map_h,
            self.rng,
        )
        return self.obstacles.free_spot(x, y, radius)

    def _summon(self, kind: str, x: float, y: float) -> None:
        self.horde.summon(kind, x, y, self.game_level, self.obstacles)

    @property
    def total_coins(self) -> int:
        return self.profile.coins

    @property
    def coins_this_run(self) -> int:
        """Monedas juntadas en la partida, depositadas o no."""
        return self.banked_coins + self.run_coins

    def buy_permanent(self, item_id: str) -> bool:
        """Compra en la tienda y guarda. False si no alcanzan las monedas.

        En la tienda de la pausa la compra además se nota ya, en la partida actual.
        """
        bought = buy(self.profile, item_id)
        if bought:
            if self.shop_in_run:
                apply_level(item_id, self.player, self.upgrades.mods)
            self.store.save(self.profile)
        return bought

    def summary(self) -> dict:
        """Estadísticas de la partida para la pantalla de Game over."""
        return {
            "time": self.elapsed,
            "level": self.experience.level,
            "game_level": self.game_level.level,
            "kills": self.kills,
            "coins": self.coins_this_run,
        }

    # --- Pantallas y pausa ---------------------------------------------------

    @property
    def game_over(self) -> bool:
        return self.screen is Screen.GAME_OVER

    def show_menu(self) -> None:
        self.screen = Screen.MENU
        self.main_menu = Selection(self._menu_options())

    def show_title(self) -> None:
        """Al abrir el juego: la intro si nunca se vio; si no, el menú."""
        if self.profile.intro_seen:
            self.show_menu()
        else:
            self.show_intro()

    def show_intro(self) -> None:
        self.screen = Screen.INTRO
        self.intro = Intro()

    def skip_intro(self) -> None:
        """Cualquier tecla o clic: corta la intro y pasa al menú."""
        self.intro.skip()
        self._update_intro(0.0)

    def _update_intro(self, dt: float) -> None:
        self.intro.tick(dt)
        if not self.intro.finished:
            return
        if not self.profile.intro_seen:
            self.profile.intro_seen = True
            self.store.save(self.profile)
        self.show_menu()

    def open_shop(self) -> None:
        """Tienda desde el menú o al caer: al salir se va al menú."""
        self.screen = Screen.SHOP
        self.shop_in_run = False
        self.shop.reset()

    def open_run_shop(self) -> None:
        """Tienda desde la pausa: deposita las monedas juntadas para poder gastarlas."""
        if self.screen is Screen.PLAYING and self.paused:
            self._deposit_run_coins()
            self.store.save(self.profile)
            self.screen = Screen.SHOP
            self.shop_in_run = True
            self.shop.reset()

    def close_shop(self) -> None:
        """Salir de la tienda: a la pausa si se abrió en partida, si no al menú."""
        if self.shop_in_run:
            self.shop_in_run = False
            self.screen = Screen.PLAYING  # sigue en pausa
        else:
            self.show_menu()

    def set_portrait(self, portrait: bool) -> None:
        """Celular vertical: se pausa y se pide girarlo (el juego es horizontal)."""
        self.touch.portrait = portrait
        if portrait:
            self.touch.release_all()
            if self.in_play:
                self.toggle_pause()

    def toggle_pause(self) -> None:
        """Solo se pausa jugando, fuera de la elección de mejoras y de la bienvenida."""
        if self.screen is Screen.PLAYING and not (self.choosing or self.welcoming or self.reading):
            self.paused = not self.paused
            self.pause_menu.reset()

    # --- Música (volumen y silencio, guardados en el perfil) ---------------------

    def apply_language(self, detected: str) -> None:
        """Activa el idioma guardado; si el jugador nunca eligió, `detected`."""
        i18n.set_language(self.profile.language or detected)

    def cycle_language(self) -> None:
        """Selector del menú: pasa al idioma siguiente y lo guarda."""
        self.profile.language = i18n.next_language(i18n.language())
        i18n.set_language(self.profile.language)
        self.store.save(self.profile)

    def toggle_mute(self) -> None:
        self.profile.audio.toggle_mute()
        self.store.save(self.profile)

    def cycle_volume(self) -> None:
        self.profile.audio.next_volume()
        self.store.save(self.profile)

    def abandon_run(self) -> None:
        """Volver al menú a mitad de partida: las monedas juntadas se guardan igual."""
        if self.screen is Screen.PLAYING:
            self._bank_run_coins()
            self.paused = False
            self.show_menu()

    # --- Mejoras al subir de nivel -------------------------------------------

    @property
    def in_play(self) -> bool:
        """Jugando de verdad: sin pausa, sin elegir, sin leer y sin la bienvenida."""
        return (
            self.screen is Screen.PLAYING
            and not self.paused
            and not self.choosing
            and not self.welcoming
            and not self.reading
        )

    @property
    def choosing(self) -> bool:
        """Eligiendo una mejora pendiente: solo después de pedirlo desde la pausa."""
        offers = (self.skill_reward, self.blessings, self.upgrades)
        return self.picking and any(o.choosing for o in offers)

    @property
    def pending_count(self) -> int:
        """Mejoras de nivel, recompensas de jefe, bendiciones y subidas sin elegir."""
        r = self.skill_reward
        return self.upgrades.pending + r.pending + r.level_ups + self.blessings.pending

    def open_pending(self) -> None:
        """Pausa → "Mejoras (N)": muestra las pendientes de a una hasta que no quede ninguna."""
        self.picking = True
        self._next_offer()
        self.picking = self.choosing

    def close_pending(self) -> None:
        """Vuelve a la pausa; lo que falta elegir queda pendiente (y la oferta, sorteada)."""
        self.picking = False

    @property
    def active_offer(self) -> SkillReward | Blessings | LevelUpChoices:
        """La oferta en pantalla: la recompensa del jefe, la bendición o las mejoras."""
        if self.skill_reward.choosing:
            return self.skill_reward
        return self.blessings if self.blessings.choosing else self.upgrades

    def move_selection(self, delta: int) -> None:
        self.active_offer.move_selection(delta)

    def choose(self, index: int) -> None:
        if self.skill_reward.choosing:
            self.skill_reward.choose(index)
        elif self.blessings.choosing:
            self.blessings.choose(index, self.player, self.upgrades.mods)
        else:
            self.run_coins += self.upgrades.choose(index, self.player)
        if self.picking:  # sigue con la próxima pendiente; sin ninguna, vuelve a la pausa
            self._next_offer()
            self.picking = self.choosing

    # --- Habilidades (game/skills/slots.py) ------------------------------------------

    def use_skill(self, slot: int) -> bool:
        """Q, W, E: usa la habilidad del espacio. False si está vacío, en recarga o sin objetivo."""
        if not self.in_play:
            return False
        p = self.player
        ctx = SkillContext((p.x, p.y), self.enemies, self.boss, self.sees, self.skill_field)
        return self.skills.use(slot, ctx)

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
        self.skill_field.update(self.enemies, dt)
        self.reap_dead()

    def reap_dead(self) -> None:
        """Saca a los muertos: cuentan para el nivel, sueltan su botín y el jefe guarda.

        Al pasar de nivel arranca el corte (game/world/level_break.py): los que quedan
        siguen vivos y sus muertes cuentan para el nivel nuevo.
        """
        boss = self.boss
        dead, gems, coins = self.horde.reap(
            config.GEM_RADIUS, config.COIN_RADIUS, self.game_level.scaling
        )
        for e in dead:
            self.kills += 1
            if not self.game_level.on_kill(e is boss):
                continue
            self.profile.best_level = max(self.profile.best_level, self.game_level.level)
            if e is boss:
                self._on_boss_defeated(self.game_level.level - 1)
            self.level_break.start(self.game_level.level)
        self._drop(gems, coins)

    def _drop(self, gems: list[Gem], coins: list[Coin]) -> None:
        self.obstacles.settle(gems)
        self.obstacles.settle(coins)
        self.gems.extend(gems)
        self.coins.extend(coins)

    def _update_enemy_attacks(self, dt: float) -> None:
        self.enemy_projectiles = update_enemy_projectiles(
            self.enemy_projectiles, self.player, self.obstacles, dt
        )
        fight = FightContext(
            self.player,
            self.obstacles,
            self.enemy_projectiles,
            config.MAX_ENEMY_PROJECTILES,
            self._summon,
        )
        self.horde.attack(fight, self.sees, dt)

    def _update_pickups(self, dt: float) -> None:
        radius = config.PICKUP_RADIUS * self.upgrades.mods.pickup_mult
        speed = config.GEM_ATTRACT_SPEED
        if self.level_break.active:  # imán global: el botín del corte vuela al jugador
            radius, speed = float("inf"), self.level_break.spec.magnet_speed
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

    def quit(self) -> None:
        self.running = False
