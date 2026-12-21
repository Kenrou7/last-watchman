"""Campos de la partida que comparten las partes de `GameState` (game/core/state.py).

`GameState` se arma con una parte por responsabilidad (pantallas, ofertas, progreso,
historia, horda, sistemas, ajustes), cada una en el paquete de su dominio. Todas
heredan de `StateBase`: acá se declaran los campos y lo que una parte usa de otra,
así cada parte se lee y se tipa sola.
"""

import random
from abc import ABC, abstractmethod
from enum import Enum

from game.combat.hurt import HurtFeedback
from game.combat.weapons import LineOfSight, Projectile, Weapon
from game.core.camera import Camera
from game.core.debug import DebugState
from game.core.save import SaveData, SaveStore
from game.core.save_transfer_view import SaveTransferView
from game.entities.enemy import Enemy
from game.entities.loot import Coin
from game.entities.player import Player
from game.progression.blessings import Blessings
from game.progression.level_up import LevelUpChoices
from game.progression.xp import Experience, Gem
from game.skills.effects import SkillField
from game.skills.reward import SkillReward
from game.skills.slots import SkillSlots
from game.story.chronicle import Chronicle
from game.story.intro import Intro
from game.tutorial.tutorial import Tutorial
from game.tutorial.tutorial_defs import Action, Trigger
from game.ui.auto_pause import AutoPause
from game.ui.menu import Selection
from game.ui.touch import TouchControls
from game.world.game_level import GameLevel
from game.world.horde import Horde
from game.world.level_break import LevelBreak
from game.world.navigation import FlowField
from game.world.obstacles import ObstacleMap


class StateBase(ABC):
    # Sesión: viven mientras el juego está abierto.
    running: bool
    debug: DebugState
    touch: TouchControls
    rng: random.Random
    map_w: int
    map_h: int
    camera: Camera
    store: SaveStore
    profile: SaveData
    shop: Selection[str]
    main_menu: Selection[Enum]  # opciones registradas en game/ui/menus/
    confirm_menu: Selection[Enum]
    pause_menu: Selection[Enum]
    shop_in_run: bool
    bosses_defeated: int
    intro: Intro
    finale: Intro
    book: Selection[int]
    tutorial: Tutorial  # carteles para jugadores nuevos (game/tutorial/)
    auto_pause: AutoPause  # pausa al salir de la partida (game/ui/auto_pause.py)
    save_transfer: SaveTransferView  # pantalla "Guardado": exportar e importar el código

    # Partida: se rearman en cada `restart()`.
    screen: Enum  # Screen, o la pantalla que registre una feature (game/ui/scene_input.py)
    paused: bool
    picking: bool
    restart_timer: float
    elapsed: float
    frames: int
    player: Player
    obstacles: ObstacleMap
    flow: FlowField
    sees: LineOfSight
    weapons: list[Weapon]
    projectiles: list[Projectile]
    enemy_projectiles: list[Projectile]
    kills: int
    gems: list[Gem]
    coins: list[Coin]
    run_coins: int
    banked_coins: int
    skills: SkillSlots
    skill_field: SkillField
    skill_reward: SkillReward
    welcome_bosses: int | None
    chronicle: Chronicle
    blessings: Blessings
    upgrades: LevelUpChoices
    experience: Experience
    checkpoint_notice: float
    hurt: HurtFeedback
    game_level: GameLevel
    horde: Horde
    level_break: LevelBreak

    # Lo que una parte usa de otra: cada una lo implementa en su módulo.

    @abstractmethod
    def restart(self, game_level: int = 1) -> None: ...

    @abstractmethod
    def show_menu(self) -> None: ...

    @property
    @abstractmethod
    def in_play(self) -> bool: ...

    @property
    @abstractmethod
    def choosing(self) -> bool: ...

    @property
    @abstractmethod
    def welcoming(self) -> bool: ...

    @property
    @abstractmethod
    def reading(self) -> bool: ...

    @property
    @abstractmethod
    def has_progress(self) -> bool: ...

    @abstractmethod
    def continue_run(self) -> None: ...

    @abstractmethod
    def _save_progress(self) -> None: ...

    @abstractmethod
    def _tutorial_notify(self, trigger: Trigger) -> None: ...

    @abstractmethod
    def _tutorial_action(self, action: Action) -> None: ...

    @abstractmethod
    def _deposit_run_coins(self) -> None: ...

    @abstractmethod
    def _bank_run_coins(self) -> None: ...

    @abstractmethod
    def _grant_story(self, boss_level: int) -> None: ...

    @abstractmethod
    def _on_boss_defeated(self, boss_level: int) -> None: ...

    @property
    @abstractmethod
    def enemies(self) -> list[Enemy]: ...

    @property
    @abstractmethod
    def boss(self) -> Enemy | None: ...

    @abstractmethod
    def _summon(self, kind: str, x: float, y: float) -> None: ...

    @abstractmethod
    def reap_dead(self) -> None: ...
