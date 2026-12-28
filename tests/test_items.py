"""Consumibles: datos, inventario, efectos, ralentización y drops."""

import random
from collections import Counter
from dataclasses import replace
from typing import TypeVar

import pytest

from game.core.validation import DefinitionError
from game.entities.enemy import Enemy
from game.entities.enemy_movement import MoveContext, move_enemies
from game.entities.player import Player
from game.items import consumable_defs as defs
from game.items import items_config
from game.items.consumable_defs import (
    CONSUMABLE_DEFS,
    DROP,
    ConsumableDef,
    DropDef,
    FlareParams,
    HolyWaterParams,
    OilParams,
    TonicParams,
    validate_drop,
)
from game.items.consumable_effects import CONSUMABLE_EFFECTS, ConsumableContext, validate_effects
from game.items.drops import ConsumablePickup, collect_consumables, roll_consumable
from game.items.inventory import Inventory
from game.skills.effects import SkillField
from game.world.obstacles import empty_map

P = TypeVar("P", FlareParams, HolyWaterParams, OilParams, TonicParams)


def params_of(kind: str, expected: type[P]) -> P:
    p = CONSUMABLE_DEFS[kind].params
    assert isinstance(p, expected)
    return p


FLARE = params_of("flare", FlareParams)
HOLY = params_of("holy_water", HolyWaterParams)
OIL = params_of("oil", OilParams)
TONIC = params_of("tonic", TonicParams)


def foe(x: float, y: float, hp: float = 1000) -> Enemy:
    return Enemy(x, y, speed=100, radius=10, damage=1, hp=hp)


def always_sees(_x: float, _y: float, _tx: float, _ty: float) -> bool:
    return True


def ctx(
    enemies: list[Enemy], boss: Enemy | None = None, player: Player | None = None
) -> ConsumableContext:
    player = player or Player(0, 0, 100, 16)
    return ConsumableContext(player, enemies, boss, always_sees, SkillField())


def stocked(**counts: int) -> Inventory:
    inv = Inventory()
    for kind, n in counts.items():
        inv.add(kind, n)
    return inv


# --- Datos validados ---------------------------------------------------------------


def test_every_consumable_has_a_name_in_both_languages_and_an_effect():
    validate_effects(CONSUMABLE_DEFS)
    assert list(CONSUMABLE_DEFS) == ["flare", "holy_water", "oil", "tonic"]
    assert {d.effect for d in CONSUMABLE_DEFS.values()} <= set(CONSUMABLE_EFFECTS)


@pytest.mark.parametrize(
    "build",
    [
        lambda: FlareParams(damage=1, radius=10, slow_factor=1.0, slow_time=1),
        lambda: FlareParams(damage=1, radius=10, slow_factor=0.0, slow_time=1),
        lambda: HolyWaterParams(dps=0, radius=10, duration=1, tick=1),
        lambda: OilParams(damage=1, radius=-1, range=1),
        lambda: TonicParams(heal_fraction=0),
        lambda: TonicParams(heal_fraction=1.2),
        lambda: ConsumableDef("tonic", 0, TonicParams(0.5)),
        lambda: DropDef(1.5, 0.1, {"oil": 1}),
        lambda: DropDef(0.1, -0.1, {"oil": 1}),
        lambda: DropDef(0.1, 0.1, {}),
        lambda: DropDef(0.1, 0.1, {"oil": 0}),
    ],
)
def test_invalid_definitions_fail_at_load(build):
    with pytest.raises(DefinitionError):
        build()


def test_drop_with_unknown_consumable_is_rejected():
    with pytest.raises(DefinitionError):
        validate_drop(DropDef(0.1, 0.1, {"nope": 1}), CONSUMABLE_DEFS)


def test_unknown_effect_is_rejected():
    bad = {"x": ConsumableDef("nope", 1, TonicParams(0.5))}
    with pytest.raises(DefinitionError):
        validate_effects(bad)


def test_drop_weights_cover_known_consumables():
    assert set(DROP.weights) <= set(CONSUMABLE_DEFS)
    assert defs.DROP.elite_chance > defs.DROP.common_chance


# --- Inventario --------------------------------------------------------------------


def test_adding_stacks_up_to_the_max_and_returns_the_rest():
    inv = Inventory()
    top = CONSUMABLE_DEFS["flare"].max_stack
    assert inv.add("flare", top - 1) == 0
    assert inv.add("flare") == 0 and inv.full("flare")
    assert inv.add("flare", 2) == 2
    assert inv.count("flare") == top


def test_a_full_type_does_not_block_other_types():
    inv = Inventory()
    inv.add("flare", CONSUMABLE_DEFS["flare"].max_stack)
    assert inv.add("tonic") == 0
    assert inv.count("tonic") == 1


def test_tab_cycles_through_every_type_in_order_and_wraps():
    inv = Inventory()
    seen = [inv.selected_kind]
    for _ in range(len(CONSUMABLE_DEFS)):
        inv.cycle()
        seen.append(inv.selected_kind)
    assert seen == [*CONSUMABLE_DEFS, "flare"]


def test_using_with_zero_does_nothing():
    inv = Inventory()
    c = ctx([foe(50, 0)])
    assert not inv.use(c)
    assert c.enemies[0].hp == 1000 and not c.field.flashes


def test_using_applies_the_effect_and_spends_one():
    inv = stocked(flare=2)
    e = foe(100, 0)
    assert inv.use(ctx([e]))
    assert inv.count("flare") == 1
    assert e.hp == 1000 - FLARE.damage


def test_select_picks_a_type():
    inv = Inventory()
    inv.select("oil")
    assert inv.selected_kind == "oil"


# --- Efectos -----------------------------------------------------------------------


def test_flare_burns_and_slows_inside_the_radius_only():
    near, far = foe(FLARE.radius - 30, 0), foe(FLARE.radius + 100, 0)
    c = ctx([near, far])
    assert CONSUMABLE_EFFECTS["flare"](FLARE, c)
    assert near.hp == 1000 - FLARE.damage and near.slow_left == FLARE.slow_time
    assert near.slow_factor == FLARE.slow_factor
    assert far.hp == 1000 and far.slow_left == 0
    assert c.field.flashes[0].kind == "flare"


def test_flare_does_not_slow_the_boss_but_hurts_it():
    boss = foe(100, 0)
    assert CONSUMABLE_EFFECTS["flare"](FLARE, ctx([boss], boss=boss))
    assert boss.hp == 1000 - FLARE.damage and boss.slow_left == 0


def test_flare_is_used_even_with_nobody_around():
    assert CONSUMABLE_EFFECTS["flare"](FLARE, ctx([]))


def test_holy_water_leaves_a_holy_puddle_that_hurts_over_time():
    e = foe(HOLY.radius - 40, 0)
    c = ctx([e])
    assert CONSUMABLE_EFFECTS["holy_water"](HOLY, c)
    (puddle,) = c.field.puddles
    assert puddle.kind == "holy" and (puddle.x, puddle.y) == (0, 0)
    for _ in range(int(HOLY.duration / 0.1) + 5):
        c.field.update([e], 0.1)
    assert e.hp < 1000 - HOLY.dps * (HOLY.duration - 1)
    assert not c.field.puddles  # se evapora


def test_holy_water_does_not_reach_enemies_outside():
    e = foe(HOLY.radius + 60, 0)
    c = ctx([e])
    CONSUMABLE_EFFECTS["holy_water"](HOLY, c)
    c.field.update([e], 1.0)
    assert e.hp == 1000


def test_oil_explodes_on_the_nearest_enemy_at_once():
    target, beside, far = foe(200, 0), foe(200 + OIL.radius - 30, 0), foe(200 + OIL.radius + 80, 0)
    c = ctx([target, beside, far])
    assert CONSUMABLE_EFFECTS["oil"](OIL, c)
    assert target.hp == 1000 - OIL.damage and beside.hp == 1000 - OIL.damage
    assert far.hp == 1000
    assert c.field.flashes[0].kind == "blast"  # sin demora: no hay frasco en vuelo
    assert not c.field.shells


def test_oil_without_a_target_in_range_is_not_spent():
    inv = stocked(oil=1)
    inv.select("oil")
    assert not inv.use(ctx([foe(OIL.range + 100, 0)]))
    assert inv.count("oil") == 1
    assert not inv.use(ctx([]))


def test_oil_ignores_a_target_behind_a_wall():
    blocked = ConsumableContext(
        Player(100, 100, 100, 16),
        [foe(200, 100)],
        None,
        lambda *_: False,  # un muro en el medio
        SkillField(),
    )
    assert not CONSUMABLE_EFFECTS["oil"](OIL, blocked)


def test_tonic_heals_the_fraction_of_max_hp():
    p = Player(0, 0, 100, 16, max_hp=100)
    p.hp = 20
    assert CONSUMABLE_EFFECTS["tonic"](TONIC, ctx([], player=p))
    assert p.hp == 20 + round(100 * TONIC.heal_fraction)


def test_tonic_does_not_overheal():
    p = Player(0, 0, 100, 16, max_hp=100)
    p.hp = 90
    CONSUMABLE_EFFECTS["tonic"](TONIC, ctx([], player=p))
    assert p.hp == 100


def test_tonic_with_full_health_is_not_spent():
    inv = stocked(tonic=1)
    inv.select("tonic")
    assert not inv.use(ctx([]))
    assert inv.count("tonic") == 1


# --- Ralentización de enemigos -----------------------------------------------------


def test_slow_keeps_the_strongest_and_longest():
    e = foe(0, 0)
    e.slow_for(2.0, 0.5)
    e.slow_for(1.0, 0.8)  # más débil y más corto: no cambia nada
    assert (e.slow_left, e.slow_factor) == (2.0, 0.5)
    e.slow_for(4.0, 0.7)  # más largo pero más débil: alarga y conserva el factor fuerte
    assert (e.slow_left, e.slow_factor) == (4.0, 0.5)
    e.slow_for(1.0, 0.3)  # más fuerte: baja el factor
    assert (e.slow_left, e.slow_factor) == (4.0, 0.3)


def test_slow_runs_out_and_restores_speed():
    e = foe(0, 0)
    e.slow_for(1.0, 0.5)
    e.tick(0.6)
    assert e.slow_left == pytest.approx(0.4) and e.slow_factor == 0.5
    e.tick(0.6)
    assert e.slow_left == 0 and e.slow_factor == 1.0


def _walked(slowed: bool) -> float:
    e = Enemy(0, 1000, speed=100, radius=10, damage=1, hp=10, kind="basic")
    if slowed:
        e.slow_for(5.0, 0.5)
    obstacles = empty_map(2000, 2000)
    ctx = MoveContext((1000, 1000), (0, 0), lambda _x, _y, tx, ty: (tx, ty), always_sees, obstacles)
    move_enemies([e], ctx, 1.0)
    return e.x


def test_a_slowed_enemy_walks_at_the_slow_factor():
    normal, slowed = _walked(False), _walked(True)
    assert normal == pytest.approx(100)
    assert slowed == pytest.approx(50)


def test_a_stunned_slowed_enemy_still_does_not_move():
    e = Enemy(0, 1000, speed=100, radius=10, damage=1, hp=10, kind="basic")
    e.slow_for(5.0, 0.5)
    e.stun_for(2.0)
    obstacles = empty_map(2000, 2000)
    ctx = MoveContext((1000, 1000), (0, 0), lambda _x, _y, tx, ty: (tx, ty), always_sees, obstacles)
    move_enemies([e], ctx, 1.0)
    assert e.x == 0 and e.stun == 1.0


# --- Drops de enemigos -------------------------------------------------------------


def test_roll_follows_the_configured_chances_with_a_fixed_seed():
    rng = random.Random(42)
    n = 20000
    common = sum(roll_consumable(False, rng) is not None for _ in range(n)) / n
    elite = sum(roll_consumable(True, rng) is not None for _ in range(n)) / n
    assert common == pytest.approx(DROP.common_chance, abs=0.006)
    assert elite == pytest.approx(DROP.elite_chance, abs=0.02)
    assert elite > 5 * common  # los élites sueltan bastante más


def test_roll_with_custom_chances_and_weights():
    only_oil = DropDef(1.0, 1.0, {"oil": 1.0})
    rng = random.Random(0)
    assert {roll_consumable(False, rng, only_oil) for _ in range(50)} == {"oil"}
    never = DropDef(0.0, 0.0, {"oil": 1.0})
    assert all(roll_consumable(True, rng, never) is None for _ in range(50))


def test_roll_picks_types_by_weight():
    rng = random.Random(7)
    sure = replace(DROP, common_chance=1.0)
    n = 12000
    kinds = Counter(roll_consumable(False, rng, sure) for _ in range(n))
    total = sum(DROP.weights.values())
    for kind, w in DROP.weights.items():
        assert kinds[kind] / n == pytest.approx(w / total, abs=0.02)


def test_same_seed_gives_the_same_drops():
    def run() -> list[str | None]:
        rng = random.Random(3)
        return [roll_consumable(True, rng) for _ in range(40)]

    assert run() == run()


# --- Recolección -------------------------------------------------------------------


def pickup(kind: str, x: float = 0, y: float = 0, value: int = 1) -> ConsumablePickup:
    return ConsumablePickup(x, y, value, 10, kind)


def collect(items: list[ConsumablePickup], inv: Inventory) -> list[ConsumablePickup]:
    p = Player(0, 0, 100, 16)
    return collect_consumables(items, inv, p, 110.0, 480.0, 1 / 60)


def test_touching_a_consumable_adds_it_to_the_inventory():
    inv = Inventory()
    assert collect([pickup("tonic")], inv) == []
    assert inv.count("tonic") == 1


def test_a_far_consumable_is_left_alone():
    inv = Inventory()
    items = [pickup("tonic", 900, 0)]
    assert collect(items, inv) == items and inv.count("tonic") == 0


def test_past_the_max_the_drop_of_other_types_is_still_collected():
    inv = Inventory()
    inv.add("flare", CONSUMABLE_DEFS["flare"].max_stack)
    left = collect([pickup("flare"), pickup("oil")], inv)
    assert inv.count("oil") == 1
    assert [i.kind for i in left] == ["flare"]  # queda en el piso, no se pierde
    assert inv.count("flare") == CONSUMABLE_DEFS["flare"].max_stack


def test_a_full_type_is_not_attracted():
    inv = Inventory()
    inv.add("flare", CONSUMABLE_DEFS["flare"].max_stack)
    item = pickup("flare", 60, 0)
    collect([item], inv)
    assert item.x == 60


def test_what_does_not_fit_goes_back_to_the_floor_at_the_player():
    inv = Inventory()
    inv.add("tonic", CONSUMABLE_DEFS["tonic"].max_stack - 1)
    left = collect([pickup("tonic", value=3)], inv)
    assert inv.full("tonic")
    assert [(i.kind, i.value) for i in left] == [("tonic", 2)]


def test_the_floor_has_a_cap_per_type_without_losing_value():
    inv = Inventory()
    inv.add("flare", CONSUMABLE_DEFS["flare"].max_stack)  # no se juntan: se acumulan
    n = items_config.MAX_FLOOR_PER_KIND + 15
    items = [pickup("flare", 500 + i, 500) for i in range(n)]
    left = collect(items, inv)
    assert len(left) == items_config.MAX_FLOOR_PER_KIND
    assert sum(i.value for i in left) == n
