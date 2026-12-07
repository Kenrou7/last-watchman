"""La horda: enemigos vivos, su aparición por oleadas y la pelea contra el jefe. Sin dibujado.

El jefe es un enemigo más de la lista, pero lo mueve y lo hace atacar su
`BossFight` (game/bosses/fight.py); el resto usa game/entities/enemy_movement.py y
game/entities/enemy_attacks.py. Los élites (game/entities/elites.py) salen solo entre los
enemigos de la oleada: ni el jefe ni sus súbditos reciben afijos.
"""

import random
from collections.abc import Callable, Iterator

from game.bosses.fight import BossFight, build_boss
from game.bosses.gen import generate_boss
from game.bosses.patterns import FightContext
from game.combat.combat import split_dead
from game.combat.weapons import LineOfSight
from game.entities import entity_config
from game.entities.affix_defs import ELITE_LOOT, MAX_ELITES
from game.entities.elites import (
    Blast,
    blasts_from,
    make_elite,
    regenerate,
    roll_affixes,
    split,
    update_blasts,
)
from game.entities.enemy import Enemy
from game.entities.enemy_attacks import update_attacks
from game.entities.enemy_defs import ENEMY_DEFS
from game.entities.enemy_movement import MoveContext, approach_direction, move_enemies
from game.entities.loot import Coin, boss_loot, elite_bonus, enemy_loot
from game.progression.xp import Gem
from game.world.game_level import GameLevel
from game.world.obstacles import ObstacleMap
from game.world.spawner import Spawner, build_enemy
from game.world.waves import EnemyScaling, pick_enemy_kind

Placer = Callable[[float], tuple[float, float]]  # radio → punto libre fuera de la vista


class Horde:
    def __init__(self, rng: random.Random, interval: float) -> None:
        self.rng = rng
        self.enemies: list[Enemy] = []
        self.spawned = 0  # enemigos aparecidos en la partida: reparte los ángulos de rodeo
        self.spawner = Spawner(interval)
        self.fight: BossFight | None = None
        self.blasts: list[Blast] = []  # explosiones de élites: aviso y después daño

    @property
    def boss(self) -> Enemy | None:
        return None if self.fight is None else self.fight.boss

    def common(self) -> Iterator[Enemy]:
        """Los enemigos sin el jefe."""
        boss = self.boss
        return (e for e in self.enemies if e is not boss)

    def elite_count(self) -> int:
        return sum(1 for e in self.enemies if e.affixes)

    def has_room(self) -> bool:
        """El jefe no cuenta para el tope de enemigos."""
        return sum(1 for _ in self.common()) < entity_config.MAX_ENEMIES

    # --- Aparición --------------------------------------------------------------

    def update_spawns(self, dt: float, level: GameLevel, place: Placer) -> None:
        rate = 1.0 if self.fight is None else self.fight.spec.tier.spawn_rate
        if rate > 0:  # durante la pelea, menos (o ningún) enemigo común
            self.spawner.interval = level.wave.spawn_interval / rate
            for _ in range(self.spawner.due(dt)):
                if not level.can_spawn:
                    break  # se terminaron los enemigos del nivel
                if self.spawn(level, place) is not None:
                    level.on_spawn()
        if level.boss_level and self.fight is None:
            self.start_boss_fight(level.level, place)

    def spawn(self, level: GameLevel, place: Placer, kind: str | None = None) -> Enemy | None:
        """Enemigo de `kind` (o de la oleada) en un punto de `place`; None si no hay lugar."""
        if kind is None:
            kind = pick_enemy_kind(level.wave.weights, self.rng)
        if not self.has_room():
            return None
        x, y = place(ENEMY_DEFS[kind].radius)
        enemy = build_enemy(kind, x, y, level.scaling)
        if self.elite_count() < MAX_ELITES:
            make_elite(enemy, roll_affixes(level.level, self.rng), level.scaling.speed_cap)
        return self._add(enemy)

    def summon(
        self, kind: str, x: float, y: float, level: GameLevel, obstacles: ObstacleMap
    ) -> None:
        """Súbdito invocado por el jefe en (x, y), si no se pasa del tope de enemigos."""
        if self.has_room():
            x, y = obstacles.free_spot(x, y, ENEMY_DEFS[kind].radius)
            self._add(build_enemy(kind, x, y, level.scaling))

    def start_boss_fight(self, level: int, place: Placer) -> BossFight:
        """Hace aparecer al jefe del nivel `level`."""
        spec = generate_boss(level)
        boss = build_boss(spec, *place(spec.radius))
        self.enemies.append(boss)
        self.fight = BossFight(spec, boss)
        return self.fight

    def end_boss_fight(self) -> None:
        """Vuelve al ritmo normal sin arrastrar el timer de la pelea (si no, salen de a varios)."""
        self.fight = None
        self.spawner.timer = 0.0

    def _add(self, enemy: Enemy) -> Enemy:
        enemy.approach_x, enemy.approach_y = approach_direction(self.spawned)
        self.spawned += 1
        self.enemies.append(enemy)
        return enemy

    # --- Muertes --------------------------------------------------------------------

    def reap(
        self, gem_r: float, coin_r: float, scaling: EnemyScaling
    ) -> tuple[list[Enemy], list[Gem], list[Coin]]:
        """Saca a los muertos y devuelve (muertos, gemas, monedas) que sueltan.

        Si murió el jefe, termina la pelea y suelta el botín de su categoría.
        Los élites sueltan botín extra y aplican sus efectos de muerte.
        """
        self.enemies, dead = split_dead(self.enemies)
        gems: list[Gem] = []
        coins: list[Coin] = []
        for e in dead:
            if self.fight is not None and e is self.fight.boss:
                g, c = boss_loot(e, self.fight.spec.tier, gem_r, coin_r)
                self.end_boss_fight()
            else:
                g, c = enemy_loot(e, ENEMY_DEFS[e.kind], self.rng, gem_r, coin_r)
                if e.affixes:
                    bonus_g, bonus_c = elite_bonus(e, ELITE_LOOT, gem_r, coin_r)
                    g, c = g + bonus_g, c + bonus_c
                    self._on_elite_death(e, scaling)
            gems.extend(g)
            coins.extend(c)
        return dead, gems, coins

    def _on_elite_death(self, elite: Enemy, scaling: EnemyScaling) -> None:
        self.blasts.extend(blasts_from(elite))
        for child in split(elite, scaling):
            if child.affixes and self.elite_count() >= MAX_ELITES:
                continue  # los hijos con afijos cuentan para el tope de élites
            if self.has_room():
                self._add(child)

    # --- Movimiento y ataques ------------------------------------------------------

    def tick(self, dt: float) -> None:
        for e in self.enemies:
            e.tick(dt)
        regenerate(self.common(), dt)

    def move(self, ctx: MoveContext, dt: float) -> None:
        move_enemies(self.common(), ctx, dt)
        if self.fight is not None:
            self.fight.move(ctx.player, ctx.waypoint, ctx.obstacles, dt)

    def attack(self, fight: FightContext, sees: LineOfSight, dt: float) -> None:
        if self.fight is not None:
            self.fight.update(fight, dt)
        update_attacks(self.common(), fight.player, sees, fight.projectiles, dt, fight.cap)
        self.blasts = update_blasts(self.blasts, fight.player, dt)
