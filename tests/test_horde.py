"""La horda (game/world/horde.py): súbditos del jefe y topes al morir un élite divisor."""

import random

from game.entities import entity_config
from game.entities.affix_defs import AFFIX_DEFS, MAX_ELITES, ArmoredDef, SplitterDef
from game.entities.elites import make_elite
from game.entities.enemy import Enemy
from game.world.game_level import GameLevel
from game.world.horde import Horde
from game.world.obstacles import Obstacle, ObstacleMap, empty_map
from game.world.spawner import build_enemy
from game.world.waves import EnemyScaling

SCALING = EnemyScaling()


def horde() -> Horde:
    return Horde(random.Random(0), interval=1.0)


def affix(effect_type: type) -> str:
    return next(a for a, d in AFFIX_DEFS.items() if isinstance(d.effect, effect_type))


def enemy(*effect_types: type, x: float = 500, y: float = 500) -> Enemy:
    e = build_enemy("basic", x, y, SCALING)
    make_elite(e, tuple(affix(t) for t in effect_types), SCALING.speed_cap)
    return e


def fill(h: Horde, n: int, *effect_types: type) -> None:
    h.enemies.extend(enemy(*effect_types) for _ in range(n))


def dying_splitter(*extra: type) -> Enemy:
    parent = enemy(SplitterDef, *extra)
    parent.hp = 0
    return parent


# --- Súbditos del jefe ------------------------------------------------------------


def test_summoned_minion_appears_in_a_free_spot_and_is_never_elite():
    h = horde()
    wall = ObstacleMap([Obstacle("wall", ((100, 100, 200, 200),))], 2000, 2000, 40)
    h.summon("basic", 200, 200, GameLevel(500), wall)
    assert len(h.enemies) == 1
    minion = h.enemies[0]
    assert not wall.overlaps(minion.x, minion.y, minion.radius)
    assert minion.affixes == ()
    assert h.spawned == 1


def test_summon_does_nothing_when_the_horde_is_full():
    h = horde()
    fill(h, entity_config.MAX_ENEMIES)
    h.summon("basic", 200, 200, GameLevel(1), empty_map(2000, 2000))
    assert len(h.enemies) == entity_config.MAX_ENEMIES


# --- Hijos de un élite divisor ----------------------------------------------------


def test_common_children_ignore_the_elite_cap():
    h = horde()
    fill(h, MAX_ELITES, ArmoredDef)
    parent = dying_splitter()
    h.enemies.append(parent)
    h.reap(5, 5, SCALING)
    splitter = AFFIX_DEFS[affix(SplitterDef)].effect
    assert isinstance(splitter, SplitterDef)
    assert len(h.enemies) - MAX_ELITES == splitter.children


def test_children_with_affixes_are_dropped_at_the_elite_cap():
    h = horde()
    fill(h, MAX_ELITES - 1, ArmoredDef)
    parent = dying_splitter(ArmoredDef)  # con él son MAX_ELITES élites
    h.enemies.append(parent)
    h.reap(5, 5, SCALING)
    # Murió el padre: queda un lugar, que ocupa el primer hijo; el resto no entra.
    assert h.elite_count() == MAX_ELITES
    assert len(h.enemies) == MAX_ELITES


def test_children_are_dropped_when_the_horde_is_full():
    h = horde()
    fill(h, entity_config.MAX_ENEMIES)
    parent = dying_splitter()
    h.enemies.append(parent)  # uno más que el tope: al morir deja un solo lugar
    h.reap(5, 5, SCALING)
    assert len(h.enemies) == entity_config.MAX_ENEMIES


# --- Aparición ----------------------------------------------------------------------


def test_a_spawn_without_room_does_not_use_up_the_level_wave():
    h = horde()
    fill(h, entity_config.MAX_ENEMIES)
    level = GameLevel(1)
    h.update_spawns(10.0, level, lambda r: (100.0, 100.0))
    assert level.spawned == 0  # el que no entró sigue pendiente para el nivel
    assert len(h.enemies) == entity_config.MAX_ENEMIES
