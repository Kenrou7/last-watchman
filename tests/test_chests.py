"""Cofres: dónde y cuándo aparecen, qué dan al abrirse y la flecha que los señala."""

import math
import random
from collections import Counter
from dataclasses import replace

import pytest

from game.core import config
from game.core.camera import Camera
from game.core.validation import DefinitionError
from game.items import items_config
from game.items.chest_defs import (
    CHESTS,
    REWARD_COINS,
    REWARD_CONSUMABLES,
    REWARD_SKILL,
    ChestDef,
)
from game.items.chest_marker import chest_marker
from game.items.chests import Chest, ChestSpawner, find_spot, open_chest, roll_reward, touched
from game.world.obstacle_gen import generate
from game.world.obstacles import ObstacleMap, empty_map

MAP = 4000
PLAYER = (MAP / 2, MAP / 2)


def walled_map() -> ObstacleMap:
    """Un mapa generado con muros, como el de una partida."""
    return generate(config.MAP_WIDTH, config.MAP_HEIGHT, PLAYER, random.Random(5))


@pytest.mark.parametrize(
    "changes",
    [
        {"interval": 0},
        {"max_chests": 0},
        {"rewards": {"nope": 1.0}},
        {"rewards": {REWARD_COINS: 0.0}},
        {"rewards": {REWARD_COINS: -1.0, REWARD_SKILL: 2.0}},
    ],
)
def test_chest_definition_is_validated(changes):
    with pytest.raises(DefinitionError):
        replace(CHESTS, **changes)


# --- Dónde aparecen ----------------------------------------------------------------


def test_chests_never_appear_inside_walls_nor_next_to_the_player():
    obstacles = walled_map()
    assert obstacles.obstacles  # el mapa de prueba sí tiene muros
    rng = random.Random(1)
    player = (obstacles.map_w / 2, obstacles.map_h / 2)
    found = 0
    for _ in range(400):
        spot = find_spot(player, obstacles, rng)
        if spot is None:
            continue
        found += 1
        assert not obstacles.overlaps(*spot, CHESTS.radius)
        assert math.hypot(spot[0] - player[0], spot[1] - player[1]) >= CHESTS.min_player_distance
        margin = CHESTS.radius
        assert margin <= spot[0] <= obstacles.map_w - margin
        assert margin <= spot[1] <= obstacles.map_h - margin
    assert found > 300


def test_a_map_with_no_valid_place_gives_none_without_crashing():
    obstacles = empty_map(MAP, MAP)
    close_only = replace(CHESTS, min_player_distance=10 * MAP)
    assert find_spot(PLAYER, obstacles, random.Random(0), close_only) is None


# --- Cuándo ------------------------------------------------------------------------


def test_the_spawner_respects_the_interval():
    spawner, chests = ChestSpawner(), list[Chest]()
    obstacles, rng = empty_map(MAP, MAP), random.Random(0)
    assert spawner.update(CHESTS.interval - 1, chests, PLAYER, obstacles, rng) is None
    assert chests == []
    assert spawner.update(1.0, chests, PLAYER, obstacles, rng) is not None
    assert len(chests) == 1
    assert spawner.update(CHESTS.interval - 1, chests, PLAYER, obstacles, rng) is None


def test_no_new_chest_once_the_max_is_reached():
    spawner = ChestSpawner()
    chests = [Chest(100, 100, 18) for _ in range(CHESTS.max_chests)]
    for _ in range(5):
        assert (
            spawner.update(CHESTS.interval, chests, PLAYER, empty_map(MAP, MAP), random.Random(0))
            is None
        )
    assert len(chests) == CHESTS.max_chests
    chests.pop()  # al abrir uno vuelve a correr el intervalo completo
    assert (
        spawner.update(CHESTS.interval - 1, chests, PLAYER, empty_map(MAP, MAP), random.Random(0))
        is None
    )


def test_with_no_room_it_retries_on_the_next_tick():
    spawner, chests = ChestSpawner(replace(CHESTS)), list[Chest]()
    obstacles, rng = empty_map(MAP, MAP), random.Random(0)
    spawner.chest = replace(CHESTS, min_player_distance=10 * MAP)  # nunca hay lugar
    assert spawner.update(CHESTS.interval, chests, PLAYER, obstacles, rng) is None
    spawner.chest = CHESTS
    assert (
        spawner.update(0.01, chests, PLAYER, obstacles, rng) is not None
    )  # no perdió lo acumulado


# --- Qué dan -----------------------------------------------------------------------


def test_reward_roll_follows_the_weights_with_a_fixed_seed():
    rng = random.Random(11)
    n = 20000
    got = Counter(roll_reward(rng) for _ in range(n))
    total = sum(CHESTS.rewards.values())
    for kind, w in CHESTS.rewards.items():
        assert got[kind] / n == pytest.approx(w / total, abs=0.015)


def reward_chest(kind: str) -> ChestDef:
    return replace(CHESTS, rewards={kind: 1.0})


def test_opening_a_consumables_chest_drops_the_configured_count_around_it():
    chest = Chest(500, 500, 18)
    loot = open_chest(chest, random.Random(2), 7, reward_chest(REWARD_CONSUMABLES))
    assert len(loot.items) == CHESTS.consumables_count
    assert not loot.coins and not loot.skill
    for item in loot.items:
        assert math.hypot(item.x - 500, item.y - 500) == pytest.approx(items_config.CHEST_SCATTER)


def test_opening_a_coins_chest_gives_the_coins():
    loot = open_chest(Chest(500, 500, 18), random.Random(2), 7, reward_chest(REWARD_COINS))
    assert sum(c.value for c in loot.coins) == CHESTS.coins
    assert not loot.items and not loot.skill


def test_opening_a_skill_chest_gives_a_skill_reward():
    loot = open_chest(Chest(500, 500, 18), random.Random(2), 7, reward_chest(REWARD_SKILL))
    assert loot.skill and not loot.items and not loot.coins


def test_touched_picks_only_chests_in_reach():
    near, far = Chest(100, 0, 18), Chest(500, 0, 18)
    assert touched([near, far], 100 - 18 - 16, 0, 16) == [near]
    assert touched([near, far], 0, 0, 16) == []


# --- Flecha al cofre ---------------------------------------------------------------


def camera() -> Camera:
    cam = Camera(config.SCREEN_WIDTH, config.SCREEN_HEIGHT, config.MAP_WIDTH, config.MAP_HEIGHT)
    cam.follow(*PLAYER)
    return cam


def test_marker_points_to_the_nearest_chest_off_screen():
    near, far = Chest(PLAYER[0] + 1500, PLAYER[1], 18), Chest(PLAYER[0] - 2500, PLAYER[1], 18)
    m = chest_marker([far, near], camera(), PLAYER)
    assert m is not None
    assert m.angle_index == 0  # a la derecha
    assert m.x == config.SCREEN_WIDTH - items_config.CHEST_MARKER.margin
    m2 = chest_marker([far], camera(), PLAYER)
    assert (
        m2 is not None and m2.angle_index == items_config.CHEST_MARKER.angles // 2
    )  # a la izquierda


def test_marker_is_none_with_the_chest_on_screen_or_without_chests():
    assert chest_marker([Chest(PLAYER[0] + 100, PLAYER[1], 18)], camera(), PLAYER) is None
    assert chest_marker([], camera(), PLAYER) is None


def test_marker_ignores_a_nearer_chest_that_is_already_visible():
    visible = Chest(PLAYER[0] + 100, PLAYER[1], 18)
    hidden = Chest(PLAYER[0], PLAYER[1] + 1800, 18)
    m = chest_marker([visible, hidden], camera(), PLAYER)
    assert m is not None
    assert m.angle_index == items_config.CHEST_MARKER.angles // 4  # hacia abajo


def test_marker_gets_stronger_the_closer_the_chest():
    far = chest_marker([Chest(PLAYER[0] + 3000, PLAYER[1], 18)], camera(), PLAYER)
    near = chest_marker([Chest(PLAYER[0] + 1000, PLAYER[1], 18)], camera(), PLAYER)
    assert far is not None and near is not None and near.alpha > far.alpha
