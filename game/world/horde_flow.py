"""La horda en `GameState`: enemigos, jefe, apariciones y muertes. Sin dibujado.

La lógica de la horda está en game/world/horde.py; acá se conecta con la cámara,
los obstáculos, el nivel de juego y el botín de la partida.
"""

from game.bosses.fight import BossFight
from game.core.state_base import StateBase
from game.entities import entity_config
from game.entities.enemy import Enemy
from game.entities.loot import Coin
from game.progression.xp import Gem
from game.tutorial.tutorial_defs import Trigger
from game.world.spawner import Spawner, spawn_position


class HordeMixin(StateBase):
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
            entity_config.ENEMY_SPAWN_MARGIN,
            radius,
            self.map_w,
            self.map_h,
            self.rng,
        )
        return self.obstacles.free_spot(x, y, radius)

    def _summon(self, kind: str, x: float, y: float) -> None:
        self.horde.summon(kind, x, y, self.game_level, self.obstacles)

    def reap_dead(self) -> None:
        """Saca a los muertos: cuentan para el nivel, sueltan su botín y el jefe guarda.

        Al pasar de nivel arranca el corte (game/world/level_break.py): los que quedan
        siguen vivos y sus muertes cuentan para el nivel nuevo.
        """
        boss = self.boss
        dead, gems, coins = self.horde.reap(
            entity_config.GEM_RADIUS, entity_config.COIN_RADIUS, self.game_level.scaling
        )
        for e in dead:
            self.kills += 1
            if not self.game_level.on_kill(e is boss):
                continue
            self.profile.best_level = max(self.profile.best_level, self.game_level.level)
            self._track_level_reached()
            if e is boss:
                self._track_boss_result(self.game_level.level - 1, won=True)
                self._on_boss_defeated(self.game_level.level - 1)
            self.level_break.start(self.game_level.level)
        self.drop_consumables(dead, boss)
        self._drop(gems, coins)

    def _drop(self, gems: list[Gem], coins: list[Coin]) -> None:
        self.obstacles.settle(gems)
        self.obstacles.settle(coins)
        self.gems.extend(gems)
        self.coins.extend(coins)
        if gems:
            self._tutorial_notify(Trigger.GEM_DROPPED)
        if coins:
            self._tutorial_notify(Trigger.COIN_DROPPED)
