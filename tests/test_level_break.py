"""Corte al pasar de nivel: los vivos siguen, imán de botín, cartel y nivel siguiente."""

import pytest

from game.combat.weapons import Projectile
from game.core.state import GameState
from game.progression.xp import Gem
from game.render.level_break import FLASH_ALPHA, break_view
from game.world import wave_defs
from game.world.game_level import GameLevel
from game.world.level_break import LevelBreak
from game.world.obstacles import ObstacleMap
from game.world.wave_defs import LEVEL_BREAK, LevelBreakDef

DT = 1 / 60


def pacifist(level: int = 1) -> GameState:
    s = GameState(seed=3)
    s.set_obstacles(ObstacleMap([], s.map_w, s.map_h, 40))
    s.player.hp = s.player.max_hp = 10**9
    s.weapons = []
    s.game_level = GameLevel(level)
    return s


def run(s: GameState, seconds: float) -> None:
    for _ in range(round(seconds / DT)):
        if s.choosing:
            s.choose(0)
        s.update(DT)


def complete_level(s: GameState) -> None:
    """Deja la cuota a una kill y mata a un enemigo."""
    s.game_level.kills = s.game_level.quota - 1
    e = s.spawn_enemy("basic")
    assert e is not None
    e.hp = 0
    s.reap_dead()


def test_completing_the_quota_leaves_the_survivors_alive():
    s = pacifist()
    survivors = [s.spawn_enemy("basic") for _ in range(4)]
    assert all(survivors)
    shot = Projectile(0, 0, 1, 0, 5, 4, 100)
    s.enemy_projectiles.append(shot)
    kills = s.kills
    complete_level(s)
    assert s.level_break.active and s.level_break.level == 2
    assert s.enemies == survivors and all(e.hp > 0 for e in s.enemies)
    assert s.enemy_projectiles == [shot]
    assert s.kills == kills + 1
    assert len(s.gems) == 1  # solo el que murió suelta botín
    assert s.game_level.level == 2 and s.game_level.kills == 0


def test_survivors_killed_during_the_break_count_for_the_new_level():
    s = pacifist()
    survivor = s.spawn_enemy("basic")
    assert survivor is not None
    complete_level(s)
    survivor.hp = 0
    s.reap_dead()
    assert s.level_break.active and s.game_level.level == 2 and s.game_level.kills == 1


def test_next_level_starts_only_after_the_banner():
    s = pacifist()
    complete_level(s)
    run(s, LEVEL_BREAK.duration - 2 * DT)
    assert s.level_break.active and s.enemies == [] and s.game_level.spawned == 0
    run(s, s.game_level.wave.spawn_interval + 4 * DT)
    assert not s.level_break.active
    assert s.enemies and s.game_level.spawned == len(s.enemies)


def test_the_new_level_gets_its_own_enemy_total():
    s = pacifist()
    run(s, 30)
    assert s.game_level.spawned == s.game_level.enemy_total
    level_1_alive = len(s.enemies)
    complete_level(s)
    run(s, LEVEL_BREAK.duration + 30)
    assert s.game_level.level == 2
    assert s.game_level.spawned == s.game_level.enemy_total
    assert len(s.enemies) == level_1_alive + s.game_level.enemy_total


def test_loot_flies_to_the_player_during_the_break():
    s = pacifist()
    p = s.player
    far = Gem(p.x + 900, p.y, 3, 6)
    s.gems.append(far)
    complete_level(s)
    before = (s.experience.level, s.experience.xp)
    run(s, LEVEL_BREAK.duration)
    assert far not in s.gems
    assert (s.experience.level, s.experience.xp) != before


def test_beating_the_boss_starts_the_break_and_keeps_its_summons():
    s = pacifist(wave_defs.BOSS_EVERY)
    run(s, DT)
    boss = s.boss
    assert boss is not None
    summons = [s.spawn_enemy("basic") for _ in range(3)]
    assert all(summons)
    boss.hp = 0
    s.reap_dead()
    assert s.boss is None and s.enemies == summons
    assert s.level_break.active and s.level_break.level == wave_defs.BOSS_EVERY + 1


def test_the_next_boss_waits_for_the_banner():
    s = pacifist(wave_defs.BOSS_EVERY - 1)
    complete_level(s)
    assert s.game_level.boss_level
    run(s, LEVEL_BREAK.duration - 2 * DT)
    assert s.boss is None
    run(s, 4 * DT)
    assert s.boss is not None


# --- Lógica del corte y lo que se ve ---------------------------------------------------


def test_level_break_counts_down():
    brk = LevelBreak(LevelBreakDef(duration=2, magnet_speed=100))
    assert not brk.active
    brk.start(5)
    assert brk.active and brk.progress == 0 and brk.level == 5
    brk.tick(1)
    assert brk.progress == pytest.approx(0.5)
    brk.tick(5)
    assert not brk.active and brk.remaining == 0


def test_break_view_flashes_first_and_then_only_shows_the_banner():
    brk = LevelBreak(LevelBreakDef(duration=1, magnet_speed=100))
    brk.start(7)
    start = break_view(brk)
    assert start.title == "Nivel 7" and start.flash_alpha == FLASH_ALPHA
    brk.tick(0.1)
    assert 0 < break_view(brk).flash_alpha < FLASH_ALPHA
    brk.tick(0.6)
    late = break_view(brk)
    assert late.flash_alpha == 0 and late.title == "Nivel 7"
