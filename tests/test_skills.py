"""Habilidades activas: bobina, mortero, campana, recarga, mejoras, recompensa del jefe,
guardado, teclas Q/E y uso por el bot."""

import json
import random
from dataclasses import replace
from typing import TypeVar

import pygame
import pytest

from game import config
from game.bot import IdleBot, SkilledBot
from game.controls import handle_event
from game.enemy import Enemy
from game.enemy_attacks import update_attacks
from game.enemy_movement import hold_by_status
from game.level_up import LevelUpChoices
from game.obstacles import empty_map
from game.player import Player
from game.progress import RunProgress
from game.save import SAVE_VERSION, MemoryStorage, SaveData, SaveStore, dump, parse
from game.sim_defs import BOT
from game.skill_defs import SKILL_DEFS, BellParams, CoilParams, MortarParams
from game.skill_effects import SkillContext, SkillField, chain_targets, densest_point
from game.skill_reward import DISCARD, LEARN, REPLACE, UPGRADE, SkillReward
from game.skills import Skill, SkillSlots
from game.spawner import build_enemy
from game.state import GameState
from game.validation import DefinitionError
from game.weapons import Projectile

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
    s.skills.equip("bell", 0)
    assert s.use_skill(0)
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


def test_cooldown_upgrade_shortens_recharge():
    slots = SkillSlots()
    slots.equip("bell", 0)
    slots.apply_upgrade("bell_cooldown")
    assert slots.skill("bell").cooldown == pytest.approx(SKILL_DEFS["bell"].cooldown - 1.2)


def test_empty_slot_does_nothing():
    assert not SkillSlots().use(0, ctx([foe(100, 0)]))
    assert not SkillSlots().use(5, ctx([foe(100, 0)]))


# --- Mejoras de habilidad --------------------------------------------------------


def test_skill_upgrades_are_offered_only_for_owned_skills():
    slots = SkillSlots()
    assert slots.upgrade_options() == []
    slots.equip("coil", 0)
    options = slots.upgrade_options()
    assert options and all(uid.startswith("coil_") for uid in options)


def test_level_up_pool_includes_skill_upgrades_only_when_owned():
    def offered(slots: SkillSlots) -> set[str]:
        choices = LevelUpChoices(random.Random(0), extra=slots)
        seen: set[str] = set()
        for _ in range(200):
            choices.pending = 1
            choices.offer = None
            choices.next_offer()
            seen.update(choices.offer or [])
        return seen

    slots = SkillSlots()
    assert not any(slots.handles(uid) for uid in offered(slots))
    slots.equip("mortar", 0)
    skill_ups = {uid for uid in offered(slots) if slots.handles(uid)}
    assert skill_ups and all(uid.startswith("mortar_") for uid in skill_ups)


def test_choosing_skill_upgrade_on_level_up_applies_it():
    slots = SkillSlots()
    slots.equip("coil", 0)
    choices = LevelUpChoices(random.Random(0), extra=slots)
    choices.pending, choices.offer = 1, ["coil_targets"]
    choices.choose(0, Player(0, 0, 100, 100))
    params = slots.skill("coil").params
    assert isinstance(params, CoilParams) and params.targets == COIL.targets + 1
    assert choices.levels == {}


def test_skill_upgrade_stops_at_max_level():
    slots = SkillSlots()
    slots.equip("coil", 0)
    for _ in range(4):
        slots.apply_upgrade("coil_targets")
    assert "coil_targets" not in slots.upgrade_options()
    with pytest.raises(ValueError):
        slots.apply_upgrade("coil_targets")


def test_upgrade_definitions_are_validated():
    from game.skill_defs import SkillUpgradeDef, validate_skill_upgrades

    bad_stat = {"x": SkillUpgradeDef("coil", "X", "{value}", "speed", 1, 1)}
    with pytest.raises(DefinitionError):
        validate_skill_upgrades(SKILL_DEFS, bad_stat)
    too_low = {"x": SkillUpgradeDef("bell", "X", "{value}", "cooldown", -5, 2)}
    with pytest.raises(DefinitionError):
        validate_skill_upgrades(SKILL_DEFS, too_low)


# --- Recompensa del jefe ---------------------------------------------------------


def reward(*owned: str) -> SkillReward:
    slots = SkillSlots()
    for i, sid in enumerate(owned):
        slots.equip(sid, i)
    r = SkillReward(random.Random(0), slots)
    r.queue()
    r.next_offer()
    return r


def test_reward_offers_two_options_of_new_skills_or_owned_upgrades():
    r = reward("coil")
    assert r.offer is not None and len(r.offer) == config.SKILL_REWARD_CHOICES
    for option in r.offer:
        if option.startswith(LEARN):
            assert option != LEARN + "coil"
        else:
            assert option.startswith(UPGRADE + "coil_")


def test_reward_learn_goes_to_free_slot():
    r = reward()
    assert r.offer is not None
    r.offer = [LEARN + "bell", LEARN + "coil"]
    r.choose(0)
    assert r.skills.owned == ["bell"] and not r.choosing and r.pending == 0


def test_reward_upgrade_applies_it():
    r = reward("bell")
    r.offer = [UPGRADE + "bell_radius", LEARN + "coil"]
    r.choose(0)
    assert r.skills.skill("bell").levels == {"bell_radius": 1}


def test_reward_without_free_slot_asks_to_replace_or_discard():
    r = reward("coil", "bell")
    r.skills.apply_upgrade("bell_damage")
    r.offer = [LEARN + "mortar", UPGRADE + "coil_damage"]
    r.choose(0)
    assert r.replacing and r.offer == [REPLACE + "0", REPLACE + "1", DISCARD]
    assert r.card(REPLACE + "1").title == "Reemplazar Campana del sereno"
    r.choose(1)
    assert r.skills.owned == ["coil", "mortar"]
    assert r.skills.skill("mortar").levels == {}
    assert not r.choosing and r.pending == 0


def test_reward_discard_keeps_skills():
    r = reward("coil", "bell")
    r.offer = [LEARN + "mortar"]
    r.choose(0)
    r.choose(2)
    assert r.skills.owned == ["coil", "bell"] and not r.choosing and r.pending == 0


def test_boss_defeat_queues_reward_before_level_up_offer():
    s = quiet_state()
    s._on_boss_defeated(1)
    s.experience.add(s.experience.needed - s.experience.xp)
    s.update(1 / 60)
    assert s.skill_reward.choosing and s.active_offer is s.skill_reward
    s.choose(0)
    assert len(s.skills.owned) == 1
    s.update(1 / 60)
    assert s.upgrades.choosing


# --- Guardado ------------------------------------------------------------------


def test_save_roundtrip_keeps_skills_in_slot_order():
    progress = RunProgress(skills={"bell": {"bell_radius": 2}, "coil": {}}, skill_rewards=1)
    data = SaveData(progress=progress)
    loaded = parse(dump(data)).progress
    assert loaded == progress
    assert loaded is not None and list(loaded.skills) == ["bell", "coil"]
    progress = RunProgress(skills={"mortar": {}, "coil": {"coil_damage": 1}})
    loaded = parse(dump(SaveData(progress=progress))).progress
    assert loaded is not None and list(loaded.skills) == ["mortar", "coil"]


def test_continue_restores_skills_and_pending_rewards():
    store = SaveStore(MemoryStorage())
    s = GameState(seed=0, store=store)
    s.skills.equip("mortar", 0)
    s.skills.equip("coil", 1)
    s.skills.apply_upgrade("coil_damage")
    s.skill_reward.pending = 1
    s._save_progress()
    s2 = GameState(seed=0, store=store)
    s2.continue_run()
    assert s2.skills.owned == ["mortar", "coil"]
    assert s2.skills.skill("coil").levels == {"coil_damage": 1}
    assert s2.skill_reward.pending == 1


def test_v2_save_migrates_to_no_skills():
    v2 = {
        "version": 2,
        "coins": 5,
        "shop_levels": {},
        "checkpoint": {"boss_level": 1},
        "progress": {
            "player_level": 3,
            "xp": 0,
            "upgrades": {},
            "weapons": [config.STARTING_WEAPON],
            "pending_choices": 0,
        },
    }
    data = parse(json.dumps(v2))
    assert data.progress is not None
    assert data.progress.skills == {} and data.progress.skill_rewards == 0
    assert json.loads(dump(data))["version"] == SAVE_VERSION == 4


@pytest.mark.parametrize(
    "skills",
    [
        {"laser": {}},
        {"coil": {"bell_radius": 1}},
        {"coil": {"coil_damage": 99}},
        {"coil": {}, "bell": {}, "mortar": {}},
    ],
)
def test_invalid_saved_skills_are_rejected(skills):
    with pytest.raises(DefinitionError):
        RunProgress(skills=skills)


@pytest.mark.parametrize(
    "skills",
    [{"coil": {}}, [{"id": "coil"}], [{"id": "laser", "upgrades": {}}], ["coil"]],
)
def test_corrupt_saved_skills_drop_progress_but_keep_profile(skills):
    raw = json.loads(dump(SaveData(coins=7, progress=RunProgress())))
    raw["progress"]["skills"] = skills
    data = parse(json.dumps(raw))
    assert data.coins == 7 and data.progress is None


# --- Teclas y bot ----------------------------------------------------------------


@pytest.mark.parametrize(("k", "slot"), [(pygame.K_q, 0), (pygame.K_e, 1)])
def test_q_and_e_use_their_slot(k: int, slot: int):
    s = quiet_state()
    s.skills.equip("bell", slot)
    handle_event(s, pygame.event.Event(pygame.KEYDOWN, key=k))
    assert not s.skills.slots[slot].ready  # type: ignore[union-attr]


def test_skills_cannot_be_used_while_paused():
    s = quiet_state()
    s.skills.equip("bell", 0)
    s.toggle_pause()
    assert not s.use_skill(0)
    assert s.skills.slots[0] is not None and s.skills.slots[0].ready


def crowded_state(n: int) -> GameState:
    s = quiet_state()
    p = s.player
    s.enemies.extend(foe(p.x + 50 + i * 10, p.y) for i in range(n))
    s.skills.equip("bell", 0)
    s.skills.equip("coil", 1)
    return s


def test_skilled_bot_uses_skills_when_surrounded():
    s = crowded_state(BOT.skill_crowd)
    SkilledBot(BOT).use_skills(s)
    assert not any(sk is not None and sk.ready for sk in s.skills.slots)


def test_skilled_bot_saves_skills_with_few_enemies():
    s = crowded_state(BOT.skill_crowd - 1)
    SkilledBot(BOT).use_skills(s)
    assert all(sk is not None and sk.ready for sk in s.skills.slots)


def test_idle_bot_never_uses_skills():
    s = crowded_state(BOT.skill_crowd + 5)
    IdleBot(replace(BOT)).use_skills(s)
    assert all(sk is not None and sk.ready for sk in s.skills.slots)


def test_hold_by_status_slides_knocked_enemy():
    s = quiet_state()
    e = foe(500, 500)
    e.knock_back(100, 0, 0.5)
    assert hold_by_status(e, s.obstacles, 0.25)
    assert e.x == pytest.approx(525) and e.knock_left == pytest.approx(0.25)
