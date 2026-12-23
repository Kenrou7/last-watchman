"""Jefes por nivel (carta 22): generación determinista, categorías, fases, avisos y botín."""

import dataclasses

import pytest

from game.bosses import boss_defs, look_defs
from game.bosses.boss_defs import PATTERNS, TIERS, BossTierDef, PatternDef
from game.bosses.fight import BossFight, build_boss
from game.bosses.gen import BossSpec, generate_boss, tier_for_level
from game.bosses.looks import Traits, is_special_level, look_for_level, shape_for_level
from game.bosses.patterns import FightContext
from game.combat.weapons import Projectile
from game.core.state import GameState
from game.core.validation import DefinitionError
from game.entities import entity_config
from game.entities.player import Player
from game.progression.progress import Checkpoint
from game.world.game_level import GameLevel
from game.world.obstacles import ObstacleMap

DT = 1 / 60
BOSS_LEVELS = range(10, 1001, 10)


def boss_state(level: int, seed: int = 0) -> GameState:
    s = GameState(seed=seed)
    s.game_level = GameLevel(level)
    return s


# --- Mismo nivel, mismo jefe -------------------------------------------------------


def test_same_level_gives_the_same_boss_in_runs_with_different_seeds():
    for level in (10, 30, 50, 100, 500):
        a = boss_state(level, seed=1).start_boss_fight()
        b = boss_state(level, seed=987).start_boss_fight()
        assert a.spec == b.spec
        assert (a.boss.max_hp, a.boss.damage, a.boss.radius, a.boss.speed) == (
            b.boss.max_hp,
            b.boss.damage,
            b.boss.radius,
            b.boss.speed,
        )


def test_boss_label_and_title_show_name_and_tier():
    spec = generate_boss(50)
    assert spec.label == f"{spec.name} · Super jefe"
    assert spec.title == f"Nivel 50 · Super jefe: {spec.name}"


# --- Categorías ----------------------------------------------------------------


@pytest.mark.parametrize(
    ("level", "label"),
    [
        (10, "Jefe"),
        (20, "Jefe"),
        (50, "Super jefe"),
        (150, "Super jefe"),
        (100, "Mega jefe"),
        (200, "Mega jefe"),
        (500, "Divinidad"),
        (1000, "Divinidad"),
    ],
)
def test_level_gets_the_highest_tier_that_divides_it(level, label):
    assert tier_for_level(level).label == label


def test_level_100_is_mega_boss_and_not_boss():
    assert tier_for_level(100).label == "Mega jefe"


def test_non_boss_level_has_no_boss():
    with pytest.raises(ValueError, match="no es de jefe"):
        generate_boss(15)


def test_each_tier_adds_complexity():
    ordered = sorted(TIERS, key=lambda t: t.every)
    for low, high in zip(ordered, ordered[1:], strict=False):
        assert high.hp > low.hp and high.damage > low.damage
        assert high.tempo > low.tempo
        assert high.slots >= low.slots and high.set_size >= low.set_size
        assert len(high.phases) >= len(low.phases)
        assert high.coins > low.coins
        assert high.death_gems * high.death_gem_value > low.death_gems * low.death_gem_value


def test_stats_scale_with_level_inside_a_tier():
    assert generate_boss(30).hp > generate_boss(20).hp > generate_boss(10).hp
    assert generate_boss(30).damage >= generate_boss(10).damage


def test_beam_only_for_mega_and_divine_and_always_in_the_last_phase():
    for level in BOSS_LEVELS:
        spec = generate_boss(level)
        used = {name for phase in spec.phases for name in phase}
        big = spec.tier.every >= 100
        assert ("beam" in used) == big, level
        if big:
            assert "beam" in spec.phases[-1], level


# --- Fases -----------------------------------------------------------------------


def fight_for(spec: BossSpec) -> tuple[BossFight, FightContext]:
    boss = build_boss(spec, 1000, 1000)
    player = Player(1200, 1000, 0, entity_config.PLAYER_RADIUS, max_hp=10**6, invulnerability=0)
    obstacles = ObstacleMap([], 4000, 4000, 40)
    ctx = FightContext(player, obstacles, [], 10_000, lambda *_: None)
    return BossFight(spec, boss), ctx


@pytest.mark.parametrize(("level", "phases"), [(10, 1), (50, 2), (100, 3), (500, 3)])
def test_phase_count_by_tier(level, phases):
    spec = generate_boss(level)
    assert len(spec.phases) == phases
    for before, after in zip(spec.phases, spec.phases[1:], strict=False):
        assert set(before) != set(after)
    assert all(len(p) == spec.tier.set_size for p in spec.phases)


@pytest.mark.parametrize("level", [50, 100, 500])
def test_phases_change_the_pattern_set_at_the_hp_thresholds(level):
    spec = generate_boss(level)
    fight, ctx = fight_for(spec)
    boss = fight.boss
    assert fight.patterns == spec.phases[0]
    for i, threshold in enumerate(spec.tier.phases, start=1):
        boss.hp = boss.max_hp * (threshold + 0.01)
        fight.update(ctx, DT)
        assert fight.phase == i - 1
        boss.hp = boss.max_hp * threshold
        fight.update(ctx, DT)
        assert fight.phase == i
        assert fight.patterns == spec.phases[i]


# --- Avisos ----------------------------------------------------------------------


def single_pattern_fight(name: str) -> tuple[BossFight, FightContext]:
    level = 100 if name == "beam" else 10
    spec = dataclasses.replace(generate_boss(level), phases=((name,),))
    return fight_for(spec)


@pytest.mark.parametrize("name", ["ring", "burst", "charge", "zone", "beam"])
def test_every_harmful_pattern_warns_before_its_damage(name):
    fight, ctx = single_pattern_fight(name)
    p, boss = ctx.player, fight.boss
    if name == "zone":  # la zona cae sobre el jugador: que se quede quieto adentro
        p.x, p.y = boss.x + 300, boss.y
    hp = p.hp
    warned_at = None
    t = 0.0
    for _ in range(int(10 / DT)):
        fight.update(ctx, DT)
        t += DT
        if warned_at is None and any(h.warning for h in fight.hazards):
            warned_at = t
            assert boss.windup > 0  # el anillo de aviso de la carta 18, alrededor del jefe
        harmed = ctx.projectiles or p.hp < hp or boss.charge_left > 0
        if harmed:
            assert warned_at is not None, "daño sin aviso"
            assert t - warned_at >= PATTERNS[name].windup - DT
            return
    pytest.fail(f"el patrón {name!r} nunca hizo efecto")


def test_summon_marks_the_spot_before_minions_appear():
    fight, ctx = single_pattern_fight("summon")
    summoned: list[tuple[str, float, float]] = []
    ctx = dataclasses.replace(ctx, summon=lambda k, x, y: summoned.append((k, x, y)))
    spots = None
    for _ in range(int(10 / DT)):
        fight.update(ctx, DT)
        if spots is None and any(h.warning for h in fight.hazards):
            spots = [(h.x, h.y) for h in fight.hazards]
        if summoned:
            break
    assert spots is not None
    assert [(x, y) for _, x, y in summoned] == spots
    assert {k for k, _, _ in summoned} == {fight.spec.minion}


def test_leaving_the_zone_during_its_warning_avoids_the_damage():
    fight, ctx = single_pattern_fight("zone")
    p, boss = ctx.player, fight.boss
    p.x, p.y = boss.x + 300, boss.y
    hp = p.hp
    moved = was_active = False
    for _ in range(int(10 / DT)):
        fight.update(ctx, DT)
        hazards = list(fight.hazards)
        if hazards and not moved:  # primer aviso: el jugador sale de la zona
            p.x, p.y = boss.x - 1500, boss.y  # lejos de la zona y de sus satélites
            moved = True
        if any(not h.warning for h in hazards):
            was_active = True
        elif was_active:
            break  # terminó la primera zona; la próxima caería donde está ahora
    assert was_active, "la zona nunca se activó"
    assert p.hp == hp


@pytest.mark.parametrize("name", ["zone", "beam"])
def test_pattern_damage_records_the_pattern_as_the_cause(name):
    fight, ctx = single_pattern_fight(name)
    p, boss = ctx.player, fight.boss
    p.max_hp = p.hp = 10**6
    p.x, p.y = boss.x + 300, boss.y
    for _ in range(int(20 / DT)):
        fight.update(ctx, DT)
        if p.last_hit is not None:
            break
    assert p.last_hit == f"boss:{name}"


# --- En la partida ---------------------------------------------------------------


def with_spawn_rate(level: int, rate: float, monkeypatch: pytest.MonkeyPatch) -> GameState:
    """Estado en el nivel de jefe `level`, con el ritmo de spawn de su categoría en `rate`."""
    tier = tier_for_level(level)
    tiers = tuple(dataclasses.replace(t, spawn_rate=rate) if t is tier else t for t in TIERS)
    monkeypatch.setattr(boss_defs, "TIERS", tiers)
    s = boss_state(level)
    s.set_obstacles(ObstacleMap([], s.map_w, s.map_h, 40))
    s.player.max_hp = s.player.hp = 10**7
    s._summon = lambda *_: None  # type: ignore[method-assign]  # súbditos: otro camino
    s.update(DT)  # aparece el jefe; el ritmo de la pelea corre desde el frame siguiente
    s.update(DT)
    assert s.boss_fight is not None
    return s


def commons_spawned_in(s: GameState, seconds: float) -> int:
    before = s.horde.spawned
    for _ in range(int(seconds / DT)):
        if s.choosing:  # subir de nivel congela la partida hasta elegir
            s.choose(0)
        if s.reading:  # la página del libro de guardia también (carta 44)
            s.close_page()
        s.update(DT)
    return s.horde.spawned - before


def test_no_common_spawns_with_a_live_boss_at_rate_zero(monkeypatch):
    s = with_spawn_rate(10, 0.0, monkeypatch)
    assert commons_spawned_in(s, 20 * s.game_level.wave.spawn_interval) == 0


def test_common_spawns_slow_down_to_the_tier_rate(monkeypatch):
    s = with_spawn_rate(10, 0.25, monkeypatch)
    interval = s.game_level.wave.spawn_interval
    assert s.spawner.interval == pytest.approx(interval / 0.25)
    assert commons_spawned_in(s, 40 * interval) == pytest.approx(10, abs=1)


def test_spawns_return_to_the_normal_rate_when_the_boss_dies(monkeypatch):
    s = with_spawn_rate(10, 0.25, monkeypatch)
    commons_spawned_in(s, 3.9 * s.spawner.interval)  # timer de la pelea casi lleno
    fight = s.boss_fight
    assert fight is not None
    fight.boss.hp = 0
    s.update(DT)
    assert s.boss_fight is None and s.game_level.level == 11
    assert s.spawner.timer < s.game_level.wave.spawn_interval  # no arrastra el de la pelea
    assert commons_spawned_in(s, s.level_break.remaining) == 0  # corte de nivel: nadie
    interval = s.game_level.wave.spawn_interval
    assert commons_spawned_in(s, 10 * interval) == pytest.approx(10, abs=1)
    assert s.spawner.interval == pytest.approx(interval)


def test_continuing_from_the_checkpoint_starts_with_normal_spawns(monkeypatch):
    s = with_spawn_rate(20, 0.0, monkeypatch)
    s.profile.checkpoint = Checkpoint(10)
    s._end_run()  # muere en plena pelea
    s.continue_run()
    assert s.game_level.level == 11 and s.boss_fight is None
    assert commons_spawned_in(s, 5 * s.game_level.wave.spawn_interval) > 0


def test_each_tier_cuts_common_spawns_during_the_fight():
    assert all(0 <= t.spawn_rate < 1 for t in TIERS)


def test_tier_with_spawn_rate_out_of_range_fails():
    for rate in (-0.1, 1.5):
        with pytest.raises(DefinitionError, match="spawn_rate"):
            dataclasses.replace(TIERS[-1], spawn_rate=rate)


def test_summons_respect_the_enemy_cap():
    s = boss_state(10)
    s.start_boss_fight()
    while s.spawn_enemy("basic"):
        pass
    n = len(s.enemies)
    s._summon("basic", s.player.x, s.player.y)
    assert len(s.enemies) == n


def test_boss_death_drops_loot_by_tier_and_advances_the_level():
    for level in (10, 50, 100, 500):
        s = boss_state(level)
        fight = s.start_boss_fight()
        fight.boss.hp = 0
        s._update_combat(0)
        tier = fight.spec.tier
        assert sum(c.value for c in s.coins) == tier.coins
        assert sum(g.value for g in s.gems) == tier.death_gems * tier.death_gem_value
        assert s.boss_fight is None and s.game_level.level == level + 1


def test_boss_projectiles_respect_the_cap():
    fight, ctx = single_pattern_fight("ring")
    ctx = dataclasses.replace(ctx, cap=3)
    ctx.projectiles.extend(Projectile(0, 0, 0, 0, 1, 1, 10) for _ in range(2))
    for _ in range(int(5 / DT)):
        fight.update(ctx, DT)
    assert len(ctx.projectiles) == 3


# --- Definiciones ----------------------------------------------------------------


def test_tier_with_slots_not_below_set_size_fails():
    jefe = TIERS[-1]
    with pytest.raises(DefinitionError, match="slots < set_size"):
        dataclasses.replace(jefe, slots=2, set_size=2)


def test_tier_with_unknown_pattern_fails():
    with pytest.raises(DefinitionError, match="desconocido"):
        dataclasses.replace(TIERS[-1], patterns=("ring", "meteor"))


def test_tier_phases_must_go_down():
    with pytest.raises(DefinitionError, match="phases"):
        dataclasses.replace(TIERS[0], phases=(0.33, 0.66))


def test_pattern_missing_a_needed_field_fails():
    with pytest.raises(DefinitionError, match="length"):
        PatternDef(windup=1, cooldown=1, damage=1, radius=10, duration=1, turn=1).check("beam")


def test_tier_validation_runs_on_real_data():
    assert isinstance(TIERS[0], BossTierDef)
    for name, d in PATTERNS.items():
        d.check(name)


# --- Movimiento del jefe ---------------------------------------------------------


def straight_to(x: float, y: float, tx: float, ty: float) -> tuple[float, float]:
    return tx, ty


def test_charging_boss_dashes_along_its_charge_and_ignores_the_target():
    fight, ctx = single_pattern_fight("charge")
    boss = fight.boss
    boss.charge_x, boss.charge_y, boss.charge_left = 1.0, 0.0, 500.0
    x0, y0 = boss.x, boss.y
    fight.move((x0, y0 + 300), straight_to, ctx.obstacles, DT)
    assert boss.x > x0 and boss.y == y0
    assert boss.charge_left < 500.0


def test_boss_stays_still_while_a_rooting_pattern_runs():
    fight, ctx = single_pattern_fight("ring")
    slot = fight.slots[0]
    slot.cooldown = 0
    fight.update(ctx, DT)
    assert slot.pattern == "ring"
    x0, y0 = fight.boss.x, fight.boss.y
    fight.move((x0 + 300, y0), straight_to, ctx.obstacles, DT)
    assert (fight.boss.x, fight.boss.y) == (x0, y0)


def test_idle_boss_chases_the_waypoint():
    fight, ctx = single_pattern_fight("ring")
    x0, y0 = fight.boss.x, fight.boss.y
    fight.move((x0 + 300, y0), straight_to, ctx.obstacles, DT)
    assert fight.boss.x > x0


def test_boss_does_not_start_a_charge_while_still_charging():
    spec = dataclasses.replace(generate_boss(10), phases=(("charge", "ring"),))
    fight, ctx = fight_for(spec)
    fight.boss.charge_left = 500.0
    slot = fight.slots[0]
    slot.cooldown = 0
    fight.update(ctx, DT)
    assert slot.pattern == "ring"


# --- Aspecto (carta 38) -------------------------------------------------------------


def special_levels(count: int) -> list[int]:
    every = boss_defs.TIERS[-2].every
    return [every * k for k in range(1, count + 1)]


def test_there_are_at_least_six_common_silhouettes():
    assert len(look_defs.BOSS_SHAPES) >= 6


def test_two_bosses_in_a_row_never_share_a_silhouette():
    shapes = [generate_boss(level).look.shape for level in range(10, 5001, 10)]
    assert all(a != b for a, b in zip(shapes, shapes[1:], strict=False))


def test_every_silhouette_shows_up_in_each_block_of_bosses():
    n = len(look_defs.BOSS_SHAPES)
    shapes = [shape_for_level(level) for level in range(10, 10 * (3 * n) + 1, 10)]
    for start in range(0, len(shapes), n):
        assert set(shapes[start : start + n]) == set(look_defs.BOSS_SHAPES)


def test_same_level_gives_the_same_look():
    assert [look_for_level(lvl) for lvl in BOSS_LEVELS] == [
        generate_boss(lvl).look for lvl in BOSS_LEVELS
    ]


def test_bosses_with_the_same_silhouette_vary_their_traits():
    naga = {
        look_for_level(lvl).traits for lvl in range(10, 3001, 10) if shape_for_level(lvl) == "naga"
    }
    assert len(naga) >= 10


def test_common_bosses_never_use_a_special_silhouette():
    commons = [lvl for lvl in range(10, 5001, 10) if not is_special_level(lvl)]
    assert {look_for_level(lvl).shape for lvl in commons} == set(look_defs.BOSS_SHAPES)


def test_special_bosses_are_exactly_the_super_mega_and_divine_ones():
    for level in range(10, 2001, 10):
        assert is_special_level(level) == (tier_for_level(level).label != "Jefe")


def test_every_special_boss_looks_unique():
    # Más que una vuelta entera de combinaciones: también vale después del nivel 36.000.
    looks = [look_for_level(lvl) for lvl in special_levels(look_defs.special_combinations() + 300)]
    assert len(set(looks)) == len(looks)
    assert {look.shape for look in looks} == set(look_defs.SPECIAL_SHAPES)


def test_special_bosses_in_a_row_change_silhouette():
    shapes = [look_for_level(lvl).shape for lvl in special_levels(2000)]
    assert all(a != b for a, b in zip(shapes, shapes[1:], strict=False))


def test_first_specials_have_no_extra_tone():
    assert all(look_for_level(lvl).tone == 0 for lvl in special_levels(100))


def test_non_boss_level_has_no_look():
    for level in (0, 15):
        with pytest.raises(ValueError):
            shape_for_level(level)
        with pytest.raises(ValueError):
            look_for_level(level)


@pytest.mark.parametrize("shapes", [("wraith", "naga"), ("wraith", "wraith", "ooze")])
def test_too_few_or_repeated_silhouettes_fail(shapes):
    with pytest.raises(DefinitionError):
        look_defs.validate_shapes(shapes)


@pytest.mark.parametrize("stride", [3 * 7, 729])
def test_special_stride_that_would_repeat_fails(stride):
    with pytest.raises(DefinitionError):
        look_defs.validate_special_stride(stride, 729)


def test_trait_out_of_range_fails():
    with pytest.raises(DefinitionError):
        Traits(horns=look_defs.TRAIT_VARIANTS)
