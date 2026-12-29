"""Sistemas que `GameState` corre en cada frame: combate, ataques enemigos, botín y
habilidades. Sin dibujado.
"""

from game.bosses.patterns import FightContext
from game.combat import combat_config
from game.combat.combat import update_projectiles
from game.core.state_base import StateBase
from game.entities import entity_config
from game.entities.enemy_attacks import update_enemy_projectiles
from game.entities.pickups import collect_pickups
from game.progression.upgrades import pickup_radius
from game.skills.effects import SkillContext
from game.tutorial.tutorial_defs import Trigger


class SystemsMixin(StateBase):
    def use_skill(self, slot: int) -> bool:
        """Q, W, E: usa la habilidad del espacio. False si está vacío, en recarga o sin objetivo."""
        if not self.in_play:
            return False
        p = self.player
        ctx = SkillContext((p.x, p.y), self.enemies, self.boss, self.sees, self.skill_field)
        return self.skills.use(slot, ctx)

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

    def _update_enemy_attacks(self, dt: float) -> None:
        self.enemy_projectiles = update_enemy_projectiles(
            self.enemy_projectiles, self.player, self.obstacles, dt
        )
        fight = FightContext(
            self.player,
            self.obstacles,
            self.enemy_projectiles,
            combat_config.MAX_ENEMY_PROJECTILES,
            self._summon,
        )
        self.horde.attack(fight, self.sees, dt)

    def _update_pickups(self, dt: float) -> None:
        radius = pickup_radius(self.upgrades.mods)
        speed = entity_config.GEM_ATTRACT_SPEED
        if self.level_break.active:  # imán global: el botín del corte vuela al jugador
            radius, speed = float("inf"), self.level_break.spec.magnet_speed
        self.gems, xp = collect_pickups(
            self.gems, entity_config.MAX_GEMS, self.player, radius, speed, dt
        )
        if xp:
            self._tutorial_notify(Trigger.GEM_COLLECTED)
            self.experience.add(xp)
        self.coins, got = collect_pickups(
            self.coins, entity_config.MAX_COINS, self.player, radius, speed, dt
        )
        self.run_coins += got
        # La atracción no mira muros: si una quedó enterrada, sale al lugar libre más cercano.
        self.obstacles.settle_buried(self.gems)
        self.obstacles.settle_buried(self.coins)
