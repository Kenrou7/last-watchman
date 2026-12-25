import random

import pytest

from game.core.state import GameState
from game.core.validation import DefinitionError
from game.entities import entity_config
from game.entities.affix_defs import (
    AFFIX_DEFS,
    ELITE_LOOT,
    ELITE_TIERS,
    MAX_ELITES,
    AffixDef,
    ArmoredDef,
    EliteTierDef,
    ExplosiveDef,
    RegenDef,
    SplitterDef,
    SwiftDef,
    VampiricDef,
    validate_tiers,
)
from game.entities.elites import (
    blasts_from,
    drain,
    make_elite,
    regenerate,
    roll_affixes,
    split,
    tier_for_level,
    update_blasts,
)
from game.entities.enemy import Enemy
from game.entities.loot import elite_bonus
from game.entities.player import Player
from game.world.obstacles import empty_map
from game.world.spawner import build_enemy
from game.world.waves import EnemyScaling, scaling_for_level


def affix_id(effect_type: type) -> str:
    return next(a for a, d in AFFIX_DEFS.items() if isinstance(d.effect, effect_type))


def effect_of(effect_type: type):
    return AFFIX_DEFS[affix_id(effect_type)].effect


def elite(*effect_types: type, kind: str = "basic", scaling: EnemyScaling | None = None) -> Enemy:
    scaling = scaling or EnemyScaling()
    e = build_enemy(kind, 100, 100, scaling)
    make_elite(e, tuple(affix_id(t) for t in effect_types), scaling.speed_cap)
    return e


# --- Efectos de cada afijo ------------------------------------------------------------


def test_armored_takes_less_damage():
    plain, armored = build_enemy("tank", 0, 0), elite(ArmoredDef, kind="tank")
    plain.take_damage(10)
    armored.take_damage(10)
    lost_plain = plain.max_hp - plain.hp
    lost_armored = armored.max_hp - armored.hp
    assert lost_armored == pytest.approx(lost_plain * effect_of(ArmoredDef).damage_taken)


def test_swift_is_faster_but_respects_level_speed_cap():
    fast = elite(SwiftDef)
    base = build_enemy("basic", 0, 0).speed
    assert fast.speed == pytest.approx(base * effect_of(SwiftDef).speed_mult)
    capped = elite(SwiftDef, scaling=EnemyScaling(speed_cap=base + 10))
    assert capped.speed == pytest.approx(base + 10)


def test_swift_never_slows_an_enemy_already_over_the_cap():
    bat = elite(SwiftDef, kind="fast", scaling=scaling_for_level(50))
    assert bat.speed == build_enemy("fast", 0, 0).speed  # 320 > tope: ni acelera ni frena


def test_regen_heals_only_after_delay_without_damage():
    e = elite(RegenDef)
    regen = effect_of(RegenDef)
    e.take_damage(10)
    hp = e.hp
    e.tick(regen.delay / 2)
    regenerate([e], regen.delay / 2)
    assert e.hp == hp  # le pegaron hace poco
    e.tick(regen.delay)
    regenerate([e], 1.0)
    assert e.hp == pytest.approx(min(e.max_hp, hp + e.max_hp * regen.heal_rate))


def test_regen_never_exceeds_max_hp_nor_revives():
    e = elite(RegenDef)
    e.since_hit = 99
    regenerate([e], 100)
    assert e.hp == e.max_hp
    e.hp = 0
    regenerate([e], 100)
    assert e.hp == 0


def test_common_enemy_does_not_regenerate():
    e = build_enemy("basic", 0, 0)
    e.take_damage(5)
    e.since_hit = 99
    regenerate([e], 10)
    assert e.hp == e.max_hp - 5


def test_vampiric_heals_when_hitting_player():
    e = elite(VampiricDef)
    e.hp = 1
    drain(e)
    assert e.hp == pytest.approx(1 + e.max_hp * effect_of(VampiricDef).heal)


def test_vampiric_heals_through_contact_in_game():
    state = GameState(seed=1)
    state.set_obstacles(empty_map(state.map_w, state.map_h))
    e = elite(VampiricDef)
    e.x, e.y = state.player.x, state.player.y
    e.hp = 1
    state.enemies = [e]
    state.weapons = []  # que el arma no lo mate antes de tocar al jugador
    state.update(0.001)
    assert state.player.hp < state.player.max_hp
    assert e.hp > 1


def test_common_enemy_does_not_heal_when_hitting():
    e = build_enemy("basic", 0, 0)
    e.hp = 1
    drain(e)
    assert e.hp == 1


def test_elite_without_vampiric_does_not_heal_when_hitting():
    e = elite(ArmoredDef, RegenDef)
    e.hp = 1
    drain(e)
    assert e.hp == 1


def test_vampiric_heals_once_alongside_other_affixes():
    e = elite(ArmoredDef, VampiricDef)
    e.hp = 1
    drain(e)
    assert e.hp == pytest.approx(1 + e.max_hp * effect_of(VampiricDef).heal)


# --- Explosivo: aviso antes del daño ---------------------------------------------------


def make_player(x: float = 100, y: float = 100) -> Player:
    return Player(x, y, 300, entity_config.PLAYER_RADIUS, max_hp=100, invulnerability=0.5)


def test_explosion_warns_before_damage():
    e = elite(ExplosiveDef)
    boom = effect_of(ExplosiveDef)
    blasts = blasts_from(e)
    assert len(blasts) == 1 and blasts[0].warning
    p = make_player(e.x, e.y)
    blasts = update_blasts(blasts, p, boom.fuse * 0.9)
    assert p.hp == p.max_hp  # todavía es aviso
    assert blasts[0].warning
    blasts = update_blasts(blasts, p, boom.fuse * 0.2)
    assert p.hp == p.max_hp - round(e.damage * boom.damage_mult)
    assert blasts and not blasts[0].warning  # se ve la explosión un rato
    assert update_blasts(blasts, p, boom.flash + 0.01) == []


def test_explosion_records_the_affix_as_the_cause():
    e = elite(ExplosiveDef)
    p = make_player(e.x, e.y)
    update_blasts(blasts_from(e), p, effect_of(ExplosiveDef).fuse + 0.01)
    assert p.last_hit == "affix:explosive"


def test_explosion_does_not_hit_player_outside_radius():
    e = elite(ExplosiveDef)
    boom = effect_of(ExplosiveDef)
    p = make_player(e.x + boom.radius + entity_config.PLAYER_RADIUS + 1, e.y)
    update_blasts(blasts_from(e), p, boom.fuse + 0.01)
    assert p.hp == p.max_hp


def test_only_explosive_elites_leave_blasts():
    assert blasts_from(build_enemy("basic", 0, 0)) == []
    assert blasts_from(elite(ArmoredDef)) == []


# --- Divisor ----------------------------------------------------------------------------


def test_splitter_spawns_smaller_children():
    parent = elite(SplitterDef)
    s = effect_of(SplitterDef)
    children = split(parent, EnemyScaling())
    assert len(children) == s.children
    for c in children:
        assert c.kind == parent.kind
        assert c.max_hp == pytest.approx(parent.max_hp * s.hp_mult)
        assert c.radius == pytest.approx(parent.radius * s.radius_mult)
        assert c.alive


def test_splitter_children_do_not_inherit_splitter():
    parent = elite(SplitterDef, ArmoredDef)
    children = split(parent, EnemyScaling())
    for c in children:
        assert affix_id(SplitterDef) not in c.affixes
        assert c.affixes == (affix_id(ArmoredDef),)  # el resto sí se hereda
        assert split(c, EnemyScaling()) == []  # no se encadena


def test_only_splitters_split():
    assert split(elite(ArmoredDef), EnemyScaling()) == []


def test_splitter_children_appear_in_game_when_it_dies():
    state = GameState(seed=1)
    parent = elite(SplitterDef)
    parent.x, parent.y = state.player.x + 400, state.player.y
    state.enemies = [parent]
    parent.hp = 0
    state._update_combat(0.0)
    assert len(state.enemies) == effect_of(SplitterDef).children
    assert all(not e.affixes for e in state.enemies)


# --- Tirada: desbloqueo y máximo por nivel --------------------------------------------


def test_no_elites_before_first_tier():
    rng = random.Random(7)
    first = ELITE_TIERS[0].level
    assert tier_for_level(first - 1) is None
    state = rng.getstate()
    assert all(roll_affixes(first - 1, rng) == () for _ in range(500))
    assert rng.getstate() == state  # no cambia las partidas de los primeros niveles


@pytest.mark.parametrize("level", [15, 20, 30, 39, 40, 60, 99, 100, 250])
def test_rolled_affixes_respect_unlock_and_max_per_level(level):
    rng = random.Random(1234)
    tier = tier_for_level(level)
    assert tier is not None
    seen_counts = set()
    for _ in range(5000):
        affixes = roll_affixes(level, rng)
        assert len(affixes) <= tier.max_affixes
        assert len(set(affixes)) == len(affixes)
        for a in affixes:
            assert AFFIX_DEFS[a].unlock_level <= level
        seen_counts.add(len(affixes))
    assert 1 in seen_counts  # con 5000 tiradas, salen élites


def tier(level: int) -> EliteTierDef:
    t = tier_for_level(level)
    assert t is not None
    return t


def test_max_affixes_reached_at_high_level():
    rng = random.Random(5)
    rolls = [roll_affixes(100, rng) for _ in range(20000)]
    assert max(len(r) for r in rolls) == tier(100).max_affixes


def test_elite_chance_matches_data():
    rng = random.Random(42)
    n = 20000
    level = 40
    rate = sum(1 for _ in range(n) if roll_affixes(level, rng)) / n
    assert rate == pytest.approx(tier(level).chance, abs=0.01)


def test_same_seed_same_affixes():
    r1, r2 = random.Random(3), random.Random(3)
    assert [roll_affixes(80, r1) for _ in range(300)] == [roll_affixes(80, r2) for _ in range(300)]


def test_custom_tiers_and_affixes():
    affixes = {
        "a": AffixDef("A", 1, (1, 2, 3), ArmoredDef(0.5)),
        "b": AffixDef("B", 10, (1, 2, 3), SwiftDef(1.2)),
    }
    tiers = [EliteTierDef(level=1, chance=1.0, max_affixes=1)]
    rng = random.Random(0)
    assert all(roll_affixes(5, rng, tiers, affixes) == ("a",) for _ in range(50))


# --- En partida: jefes, tope y botín ---------------------------------------------------


def spawn_many(state: GameState, n: int) -> None:
    for _ in range(n):
        state.spawn_enemy("basic")


def test_spawns_include_elites_at_high_level_and_respect_cap():
    state = GameState(seed=11)
    state.restart(game_level=101)
    spawn_many(state, entity_config.MAX_ENEMIES)
    elites = [e for e in state.enemies if e.affixes]
    assert elites
    assert len(elites) <= MAX_ELITES


def test_no_elites_at_low_level():
    state = GameState(seed=11)
    spawn_many(state, 200)
    assert not any(e.affixes for e in state.enemies)


def test_boss_never_gets_affixes():
    state = GameState(seed=3)
    state.restart(game_level=100)
    state.start_boss_fight()
    assert state.boss is not None and state.boss.affixes == ()


def test_elite_drops_extra_loot():
    e = elite(ArmoredDef, VampiricDef)
    gems, coins = elite_bonus(e, ELITE_LOOT, 4, 4)
    assert len(gems) == 2 * ELITE_LOOT.gems_per_affix
    assert sum(c.value for c in coins) == 2 * ELITE_LOOT.coins_per_affix


def test_common_enemy_gets_no_bonus():
    assert elite_bonus(build_enemy("basic", 0, 0), ELITE_LOOT, 4, 4) == ([], [])


# --- Validación al cargar ---------------------------------------------------------------


@pytest.mark.parametrize(
    "build",
    [
        lambda: ArmoredDef(damage_taken=1.0),
        lambda: SwiftDef(speed_mult=1.0),
        lambda: ExplosiveDef(radius=0, fuse=1, damage_mult=1, flash=0.1),
        lambda: ExplosiveDef(radius=50, fuse=0, damage_mult=1, flash=0.1),
        lambda: RegenDef(heal_rate=0, delay=1),
        lambda: SplitterDef(children=0, hp_mult=0.5, radius_mult=0.5, xp_mult=0.5),
        lambda: VampiricDef(heal=0),
        lambda: AffixDef("x", 0, (1, 2, 3), ArmoredDef(0.5)),
        lambda: EliteTierDef(level=1, chance=1.5, max_affixes=1),
        lambda: EliteTierDef(level=1, chance=0.5, max_affixes=0),
    ],
)
def test_invalid_definitions_fail_fast(build):
    with pytest.raises(DefinitionError):
        build()


def test_tier_asking_more_affixes_than_unlocked_fails():
    with pytest.raises(DefinitionError):
        validate_tiers([EliteTierDef(level=15, chance=0.1, max_affixes=3)], AFFIX_DEFS)


def test_tiers_must_be_increasing():
    with pytest.raises(DefinitionError):
        validate_tiers(
            [
                EliteTierDef(level=40, chance=0.1, max_affixes=1),
                EliteTierDef(level=15, chance=0.1, max_affixes=1),
            ],
            AFFIX_DEFS,
        )


def test_tier_without_unlocked_affixes_rolls_common_enemies():
    late = {"a": AffixDef("A", 50, (1, 2, 3), ArmoredDef(0.5))}
    tiers = [EliteTierDef(level=1, chance=1.0, max_affixes=1)]
    rng = random.Random(0)
    assert all(roll_affixes(5, rng, tiers, late) == () for _ in range(20))
