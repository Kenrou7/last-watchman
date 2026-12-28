"""Estado del juego: coordina los sistemas en cada frame. Lógica pura, sin pantalla.

`GameState` se arma con una parte por responsabilidad, cada una en su paquete y con
los campos compartidos declarados en game/core/state_base.py:

- pantallas y pausa: game/ui/screen_flow.py
- ofertas pendientes (mejoras, bendiciones, habilidades): game/progression/offers.py
- monedas, punto de guardado y tienda: game/progression/run_progress.py
- historia, libro y final: game/story/story_flow.py
- horda, jefe y muertes: game/world/horde_flow.py
- combate, ataques enemigos, botín y habilidades: game/core/systems.py
- idioma y música: game/core/preferences.py
- tutorial: game/tutorial/tutorial_flow.py
- exportar e importar el guardado: game/core/save_transfer.py
- pantalla de novedades y su marca de "nuevo": game/news/news_flow.py
- submenús del menú de inicio (Historia, Opciones): game/ui/submenu_flow.py
- permiso y eventos de métricas: game/telemetry/telemetry_flow.py
- consumibles y cofres: game/items/items_flow.py

Acá quedan solo la creación de la partida y el orden de cada frame.
"""

import random
from functools import partial

from game.combat import combat_config
from game.combat.combat import contact_damage
from game.combat.hurt import HurtFeedback
from game.combat.weapons import create_weapon
from game.core import config
from game.core.camera import Camera
from game.core.debug import DebugState
from game.core.preferences import PreferencesMixin
from game.core.save import SaveStore
from game.core.save_transfer import SaveTransferMixin
from game.core.save_transfer_view import SaveTransferView
from game.core.storage import MemoryStorage
from game.core.systems import SystemsMixin
from game.entities import entity_config
from game.entities.elites import drain
from game.entities.enemy import separate
from game.entities.enemy_movement import MoveContext
from game.entities.player import Player
from game.entities.player_motion import walk
from game.items.items_flow import ItemsMixin
from game.news.news_flow import NewsMixin
from game.news.news_view import NewsView
from game.progression import progression_config
from game.progression.blessings import Blessings
from game.progression.level_fx import LevelUpFeedback
from game.progression.level_up import LevelUpChoices
from game.progression.offers import OffersMixin
from game.progression.run_progress import ProgressMixin
from game.progression.shop import apply_permanent
from game.progression.shop_defs import SHOP_DEFS
from game.progression.xp import Experience, log_level_up
from game.skills.effects import SkillField
from game.skills.reward import SkillReward
from game.skills.slots import starting_slots
from game.story.chronicle import Chronicle
from game.story.intro import FINALE, Intro
from game.story.story_flow import StoryMixin
from game.telemetry.consent_view import consent_menu
from game.telemetry.telemetry import Sender, Telemetry
from game.telemetry.telemetry_flow import TelemetryMixin
from game.tutorial.tutorial import Tutorial
from game.tutorial.tutorial_defs import Trigger
from game.tutorial.tutorial_flow import TutorialMixin
from game.ui.auto_pause import AutoPause
from game.ui.menu import Screen, Selection
from game.ui.menu_items import CONFIRM_MENU, OPTIONS_MENU, PAUSE_MENU
from game.ui.screen_flow import ScreenMixin
from game.ui.submenu_flow import SubmenuMixin
from game.ui.submenu_view import SubmenuOption
from game.ui.touch import TouchControls
from game.world.game_level import GameLevel
from game.world.horde import Horde
from game.world.horde_flow import HordeMixin
from game.world.level_break import LevelBreak
from game.world.navigation import FlowField, clear_line
from game.world.obstacle_gen import generate as generate_obstacles
from game.world.obstacles import ObstacleMap
from game.world.wave_defs import LEVEL_BREAK


class GameState(
    ScreenMixin,
    OffersMixin,
    ProgressMixin,
    StoryMixin,
    HordeMixin,
    SystemsMixin,
    PreferencesMixin,
    TutorialMixin,
    SaveTransferMixin,
    NewsMixin,
    SubmenuMixin,
    TelemetryMixin,
    ItemsMixin,
):
    def __init__(
        self,
        seed: int | None = None,
        store: SaveStore | None = None,
        debug: DebugState | None = None,
        tutorial: bool = False,
        sender: Sender | None = None,
        distinct_id: str = "anonymous",
    ):
        """Arranca jugando (tests); el juego llama a `show_menu()` al abrir.

        Sin `store`, el guardado vive solo en memoria (tests). Sin `debug`, el modo
        debug no se puede prender. Sin `tutorial`, sus carteles no aparecen (así los
        tests de otros sistemas no quedan frenados en el primero). Sin `sender`
        (desktop, previews, tests) no se envían métricas; con uno, solo si el jugador
        dio permiso (`profile.analytics`).
        """
        self.running = True
        self.debug = debug if debug is not None else DebugState()
        self.touch = TouchControls()  # celular: joystick y botones (game/ui/touch.py)
        self.auto_pause = AutoPause()  # pausa al salir de la partida (game/ui/auto_pause.py)
        self.rng = random.Random(seed)
        self.map_w = config.MAP_WIDTH
        self.map_h = config.MAP_HEIGHT
        self.camera = Camera(config.SCREEN_WIDTH, config.SCREEN_HEIGHT, self.map_w, self.map_h)
        self.store = store if store is not None else SaveStore(MemoryStorage())
        self.profile = self.store.load()  # monedas y mejoras permanentes entre partidas
        self.tutorial = Tutorial(self.profile.tutorial, enabled=tutorial)
        self.save_transfer = SaveTransferView()
        self.news_view = NewsView()
        self.telemetry = Telemetry(sender, lambda: self.profile.analytics, distinct_id)
        self.consent_asked = False
        self.consent_menu = consent_menu()
        self.shop = Selection(list(SHOP_DEFS))
        self.main_menu = Selection(self._menu_options())
        self.confirm_menu = Selection(CONFIRM_MENU.options(self))
        self.submenu = OPTIONS_MENU  # se cambia al abrir un submenú
        self.submenu_menu = Selection([SubmenuOption.BACK])
        self.submenu_opener = SubmenuOption.BACK
        self.pause_menu = Selection(PAUSE_MENU.options(self))
        self.shop_in_run = False  # tienda abierta desde la pausa: al salir vuelve a la partida
        self.bosses_defeated = 0  # en toda la sesión: la música lo usa para la victoria
        self.intro = Intro()
        self.finale = Intro(FINALE)
        self.book = Selection([0])  # páginas del libro de guardia: se arma al abrirlo
        self.restart(tracked=False)  # la partida de relleno al abrir no es una partida jugada

    def restart(self, game_level: int = 1, *, tracked: bool = True) -> None:
        """Empieza una partida desde cero en ese nivel de juego (no toca el guardado).

        `tracked=False` no cuenta el comienzo en las métricas (el arranque del juego).
        """
        self.screen = Screen.PLAYING
        self.paused = False
        self.picking = False  # eligiendo mejoras pendientes desde la pausa
        self.restart_timer = 0.0  # s que faltan para reiniciar solo después de caer
        self.elapsed = 0.0  # solo estadística: la dificultad la da el nivel de juego
        self.frames = 0
        self.player = Player(
            self.map_w / 2,
            self.map_h / 2,
            entity_config.PLAYER_SPEED,
            entity_config.PLAYER_RADIUS,
            max_hp=entity_config.PLAYER_MAX_HP,
            invulnerability=entity_config.PLAYER_INVULNERABILITY,
        )
        self.set_obstacles(
            generate_obstacles(self.map_w, self.map_h, (self.player.x, self.player.y), self.rng)
        )
        self.weapons = [create_weapon(combat_config.STARTING_WEAPON)]
        self.projectiles = []
        self.enemy_projectiles = []
        self.kills = 0
        self.gems = []
        self.coins = []
        self.run_coins = 0  # juntadas y todavía sin depositar
        self.banked_coins = 0  # de esta partida, ya depositadas (al abrir la tienda en la pausa)
        self.skills = starting_slots()
        self.skill_field = SkillField()
        self.skill_reward = SkillReward(self.rng, self.skills)
        self.reset_items()
        self.welcome_bosses: int | None = None  # bienvenida a las habilidades pendiente
        self.chronicle = Chronicle()  # animación, páginas y final de los jefes vencidos
        self.blessings = Blessings(self.rng)
        self.upgrades = LevelUpChoices(self.rng)
        apply_permanent(self.profile, self.player, self.upgrades.mods)
        self.experience = Experience(progression_config.XP_BASE, progression_config.XP_EXPONENT)
        self.experience.on_level_up.append(log_level_up)
        self.experience.on_level_up.append(self.upgrades.queue)
        self.experience.on_level_up.append(self.skill_reward.on_player_level)
        self.experience.on_level_up.append(lambda _: self._tutorial_notify(Trigger.LEVEL_UP))
        self.level_fx = LevelUpFeedback()  # anillo, "¡Nivel N!" y jingle al subir de nivel
        self.experience.on_level_up.append(self.level_fx.trigger)
        self.checkpoint_notice = 0.0  # s que queda el aviso "Punto de guardado"
        self.hurt = HurtFeedback()  # viñeta roja y golpe sonoro al recibir daño
        self.game_level = GameLevel(game_level)
        self.horde = Horde(self.rng, self.game_level.wave.spawn_interval)
        self.level_break = LevelBreak(LEVEL_BREAK)
        self.camera.follow(self.player.x, self.player.y)
        self._tutorial_notify(Trigger.START)
        if tracked:
            self._track_run_started(game_level)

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
        self.level_fx.update(dt)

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
        separate(self.enemies, entity_config.SEPARATION_STRENGTH)
        self.obstacles.push_bodies(self.enemies)

        self._update_combat(dt)
        self._update_enemy_attacks(dt)
        self._update_pickups(dt)
        self._update_items(dt)
        self._check_enemy_near()
        hitter = contact_damage(self.enemies, p)
        if hitter is not None:
            drain(hitter)
        self.hurt.update(dt, p)

        if not p.alive:
            self._end_run()
        else:
            self._next_story()

    def _end_run(self) -> None:
        """Cae el jugador: "Caíste" y, pasada la espera, sigue solo desde el punto de guardado."""
        self.screen = Screen.GAME_OVER
        self.restart_timer = config.RESTART_DELAY
        self._bank_run_coins()
        self._track_death()

    def _tick_restart(self, dt: float) -> None:
        self.restart_timer -= dt
        if self.restart_timer <= 0:
            self.continue_run()  # al caer se guardó el progreso, como en "Continuar"

    def summary(self) -> dict:
        """Estadísticas de la partida para la pantalla de Game over."""
        return {
            "time": self.elapsed,
            "level": self.experience.level,
            "game_level": self.game_level.level,
            "kills": self.kills,
            "coins": self.coins_this_run,
        }

    @property
    def in_play(self) -> bool:
        """Jugando de verdad: sin pausa, sin elegir, sin leer y sin la bienvenida."""
        return (
            self.screen is Screen.PLAYING
            and not self.paused
            and not self.choosing
            and not self.welcoming
            and not self.reading
            and self.tutorial_step is None
        )

    def quit(self) -> None:
        self.running = False
