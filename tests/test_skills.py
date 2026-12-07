"""Habilidades activas: bobina, mortero, campana, recarga, espacios, teclas Q/W/E y uso
por el bot. Los niveles, la recompensa del jefe y el guardado: tests/test_skill_levels.py."""

from dataclasses import replace
from typing import TypeVar

import pygame
import pytest

from game.combat.weapons import Projectile
from game.core.save import SaveStore
from game.core.state import GameState
from game.core.storage import MemoryStorage
from game.entities.enemy import Enemy
from game.entities.enemy_attacks import update_attacks
from game.entities.enemy_movement import hold_by_status
from game.entities.player import Player
from game.sim.bot import IdleBot, SkilledBot
from game.sim.sim_defs import BOT
from game.skills.effects import SkillContext, SkillField, chain_targets, densest_point
from game.skills.skill_defs import SKILL_DEFS, STARTING_SKILL, BellParams, CoilParams, MortarParams
from game.skills.slots import Skill, SkillSlots
from game.ui.controls import handle_event
from game.ui.input import SKILL_KEYS
from game.world.obstacles import empty_map
from game.world.spawner import build_enemy

P = TypeVar("P", CoilParams, MortarParams, BellParams)


def params_of(skill_id: str, kind: type[P]) -> P:
    p = SKILL_DEFS[skill_id].params
    assert isinstance(p, kind)
    return p


COIL = params_of("coil", CoilParams)
MORTAR = params_of("mortar", MortarParams)
BELL = params_of("bell", BellParams)


def foe(x: float, y: float, hp: float = 1000) -> Enemy:
    return Enemy(x, y, speed=100, radius=10, damage=1, hp=hp)


def always_sees(_x: float, _y: float, _tx: float, _ty: float) -> bool:
    return True


def ctx(enemies: list[Enemy], boss: Enemy | None = None, origin=(0.0, 0.0)) -> SkillContext:
    return SkillContext(origin, enemies, boss, always_sees, SkillField())


def quiet_state() -> GameState:
    s = GameState(seed=1, store=SaveStore(MemoryStorage()))
    s.set_obstacles(empty_map(s.map_w, s.map_h))
    s.enemies.clear()
    s.gems.clear()
    return s


# --- Bobina de descarga ----------------------------------------------------------


def test_coil_jumps_to_at_most_n_enemies_without_repeating():
    line = [foe(100 * (i + 1), 0) for i in range(8)]
    chain = chain_targets((0, 0), line, COIL)
    assert chain == line[: COIL.targets]
    assert len({id(e) for e in chain}) == len(chain)


def test_coil_does_not_bounce_back_between_two_enemies():
    a, b = foe(100, 0), foe(150, 0)
    assert chain_targets((0, 0), [a, b], COIL) == [a, b]


def test_coil_chain_stops_when_next_is_beyond_jump_radius():
    near, far = foe(100, 0), foe(100 + COIL.jump_radius + 50, 0)
    assert chain_targets((0, 0), [near, far], COIL) == [near]


def test_coil_without_target_in_range_is_not_used():
    s = Skill("coil")
    assert not s.use(ctx([foe(COIL.range + 100, 0)]))
    assert s.ready


def test_coil_damages_and_stuns_each_target_for_x_seconds():
    enemies = [foe(100, 0), foe(200, 0)]
    c = ctx(enemies)
    assert Skill("coil").use(c)
    for e in enemies:
        assert e.hp == 1000 - COIL.damage
        assert e.stun == pytest.approx(COIL.stun)
        assert e.held
    assert [f.kind for f in c.field.flashes] == ["arc"]


def test_coil_hits_boss_but_does_not_stun_it():
    boss = foe(100, 0)
    assert Skill("coil").use(ctx([boss], boss=boss))
    assert boss.hp == 1000 - COIL.damage and boss.stun == 0


def test_stunned_enemy_does_not_move_until_stun_ends():
    s = quiet_state()
    p = s.player
    e = foe(p.x + 300, p.y)
    s.enemies.append(e)
    e.stun_for(COIL.stun)
    steps = int(COIL.stun * 60) - 2
    for _ in range(steps):
        s.update(1 / 60)
    assert (e.x, e.y) == (p.x + 300, p.y)
    for _ in range(10):
        s.update(1 / 60)
    assert e.x < p.x + 300


def test_stun_does_not_shorten_a_longer_one():
    e = foe(0, 0)
    e.stun_for(3.0)
    e.stun_for(1.0)
    assert e.stun == 3.0


def test_stunned_archer_does_not_attack():
    archer = build_enemy("archer", 300, 0)
    archer.attack_cooldown = 0
    archer.stun_for(1.0)
    shots: list[Projectile] = []
    for _ in range(30):
        update_attacks([archer], Player(0, 0, 100, 100), always_sees, shots, 1 / 60, cap=100)
    assert shots == [] and archer.windup == 0


# --- Mortero de aceite -----------------------------------------------------------


def test_mortar_targets_densest_group_inside_band():
    lone = foe(300, 0)
    group = [foe(0, 400 + i * 5) for i in range(5)]
    too_close = [foe(50 + i, 0) for i in range(10)]  # más denso, pero fuera de la franja
    too_far = [foe(-900 - i, 0) for i in range(10)]
    target = densest_point((0, 0), [lone, *group, *too_close, *too_far], MORTAR)
    assert target is not None
    assert target[0] == 0 and 400 <= target[1] <= 420


def test_mortar_without_enemies_in_band_aims_at_closer_ones():
    near = foe(100, 0)
    assert densest_point((0, 0), [near], MORTAR) == (100, 0)


def test_mortar_without_enemies_in_range_is_not_used():
    s = Skill("mortar")
    assert not s.use(ctx([foe(MORTAR.max_range + 100, 0)]))
    assert s.ready


def test_mortar_shell_does_not_hit_anything_in_flight():
    blocker = foe(150, 0)  # en el camino al grupo
    group = [foe(300 + i * 5, 0) for i in range(4)]
    c = ctx([blocker, *group])
    assert Skill("mortar").use(c)
    shell = c.field.shells[0]
    c.field.update(c.enemies, MORTAR.flight_time / 2)
    assert shell.altitude > 0
    assert all(e.hp == 1000 for e in c.enemies)
    assert c.field.puddles == []


def test_mortar_shell_follows_a_parabola():
    c = ctx([foe(400, 0)])
    Skill("mortar").use(c)
    shell = c.field.shells[0]
    assert shell.altitude == 0
    shell.elapsed = MORTAR.flight_time / 2
    assert shell.altitude == pytest.approx(MORTAR.arc_height)
    assert shell.ground == pytest.approx((200, 0))


def test_mortar_blast_damages_area_and_leaves_fire():
    group = [foe(400 + i * 5, 0) for i in range(3)]
    outside = foe(400, MORTAR.blast_radius + 50)
    c = ctx([*group, outside])
    Skill("mortar").use(c)
    c.field.update(c.enemies, MORTAR.flight_time - 0.01)
    c.field.update(c.enemies, 1 / 60)  # cae en este frame
    first_burn = MORTAR.fire_dps * MORTAR.fire_tick  # el charco quema al nacer
    assert all(e.hp == 1000 - MORTAR.damage - first_burn for e in group)
    assert outside.hp == 1000
    assert len(c.field.puddles) == 1
    assert "blast" in [f.kind for f in c.field.flashes]


def test_fire_puddle_burns_for_its_duration_then_goes_out():
    e = foe(400, 0)
    c = ctx([e])
    Skill("mortar").use(c)
    c.field.update(c.enemies, MORTAR.flight_time)
    dt = 1 / 60
    for _ in range(int(MORTAR.fire_time / dt) + 5):
        c.field.update(c.enemies, dt)
    burned = 1000 - MORTAR.damage - e.hp
    one_tick = MORTAR.fire_dps * MORTAR.fire_tick
    assert burned == pytest.approx(MORTAR.fire_dps * MORTAR.fire_time, abs=one_tick)
    assert c.field.puddles == []


# --- Campana del sereno ----------------------------------------------------------


def test_bell_pushes_enemies_in_radius_outward():
    s = quiet_state()
    p = s.player
    right, left = foe(p.x + 100, p.y), foe(p.x - 100, p.y)
    far = foe(p.x, p.y + BELL.radius + 100)  # fuera del radio y del camino de los empujados
    s.enemies.extend([right, left, far])
    s.skills.reset({"bell": 1})
    assert s.use_skill(s.skills.slot_of("bell"))
    assert right.hp == left.hp == 1000 - BELL.damage and far.hp == 1000
    assert far.knock_left == 0
    for _ in range(int(BELL.knock_time * 60)):
        s.update(1 / 60)
    assert right.x == pytest.approx(p.x + 100 + BELL.knockback, abs=10)
    assert left.x == pytest.approx(p.x - 100 - BELL.knockback, abs=10)


def test_bell_rings_even_without_enemies():
    c = ctx([])
    assert Skill("bell").use(c)
    assert [f.kind for f in c.field.flashes] == ["bell"]


def test_bell_does_not_push_the_boss():
    boss = foe(50, 0)
    Skill("bell").use(ctx([boss], boss=boss))
    assert boss.hp == 1000 - BELL.damage and not boss.held


# --- Recarga ---------------------------------------------------------------------


def test_skill_on_cooldown_cannot_be_used():
    s = Skill("bell")
    assert s.use(ctx([]))
    assert not s.ready and s.charge == 0
    assert not s.use(ctx([]))
    s.tick(s.cooldown - 0.1)
    assert not s.use(ctx([]))
    s.tick(0.1)
    assert s.ready and s.charge == 1
    assert s.use(ctx([]))


def test_empty_slot_does_nothing():
    slots = SkillSlots()
    assert not slots.use(0, ctx([foe(100, 0)]))
    assert not slots.use(5, ctx([foe(100, 0)]))


def test_each_skill_has_its_own_fixed_slot():
    slots = SkillSlots()
    slots.learn("bell")
    slots.learn("coil")
    assert slots.owned == ["coil", "bell"]  # el orden de SKILL_DEFS, no el de aprendizaje
    assert slots.slots[list(SKILL_DEFS).index("bell")] is slots.skill("bell")
    assert len(slots.slots) == len(SKILL_DEFS)
    with pytest.raises(ValueError):
        slots.learn("coil")


def test_new_run_starts_with_the_starting_skill():
    s = GameState(seed=0)
    assert s.skills.levels == {STARTING_SKILL: 1}


# --- Teclas y bot ----------------------------------------------------------------


@pytest.mark.parametrize(
    ("k", "sid"), [(pygame.K_q, "coil"), (pygame.K_w, "mortar"), (pygame.K_e, "bell")]
)
def test_q_w_e_use_their_skill(k: int, sid: str):
    s = quiet_state()
    s.skills.reset({"coil": 1, "mortar": 1, "bell": 1})
    s.enemies.append(foe(s.player.x + 300, s.player.y))  # objetivo para bobina y mortero
    handle_event(s, pygame.event.Event(pygame.KEYDOWN, key=k))
    assert [sk.id for sk in s.skills.slots if sk is not None and not sk.ready] == [sid]


def test_skill_keys_cover_every_skill_in_order():
    assert sorted(SKILL_KEYS.values())[: len(SKILL_DEFS)] == list(range(len(SKILL_DEFS)))
    assert pygame.K_r in SKILL_KEYS  # una cuarta habilidad usaría la R


def test_skills_cannot_be_used_while_paused():
    s = quiet_state()
    s.skills.reset({"bell": 1})
    slot = s.skills.slot_of("bell")
    s.toggle_pause()
    assert not s.use_skill(slot)
    assert s.skills.skill("bell").ready


def crowded_state(n: int) -> GameState:
    s = quiet_state()
    p = s.player
    s.enemies.extend(foe(p.x + 50 + i * 10, p.y) for i in range(n))
    s.skills.reset({"coil": 1, "bell": 1})
    return s


def test_skilled_bot_uses_skills_when_surrounded():
    s = crowded_state(BOT.skill_crowd)
    SkilledBot(BOT).use_skills(s)
    assert not any(sk is not None and sk.ready for sk in s.skills.slots)


def test_skilled_bot_saves_skills_with_few_enemies():
    s = crowded_state(BOT.skill_crowd - 1)
    SkilledBot(BOT).use_skills(s)
    assert all(sk is None or sk.ready for sk in s.skills.slots)


def test_idle_bot_never_uses_skills():
    s = crowded_state(BOT.skill_crowd + 5)
    IdleBot(replace(BOT)).use_skills(s)
    assert all(sk is None or sk.ready for sk in s.skills.slots)


def test_hold_by_status_slides_knocked_enemy():
    s = quiet_state()
    e = foe(500, 500)
    e.knock_back(100, 0, 0.5)
    assert hold_by_status(e, s.obstacles, 0.25)
    assert e.x == pytest.approx(525) and e.knock_left == pytest.approx(0.25)


def test_hold_by_status_with_still_knock_keeps_enemy_in_place():
    s = quiet_state()
    e = foe(500, 500)
    e.knock_back(0, 0, 0.5)
    assert hold_by_status(e, s.obstacles, 0.25)
    assert (e.x, e.y) == (500, 500) and e.knock_left == pytest.approx(0.25)
