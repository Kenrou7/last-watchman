"""Consumibles y cofres dentro de la partida: drops, cofres, teclas, bot y dibujado."""

import random
from dataclasses import replace

import pygame
import pytest

from game.core import config
from game.core.save import SaveStore
from game.core.state import GameState
from game.core.storage import MemoryStorage
from game.entities.enemy import Enemy
from game.items import items_config
from game.items.chest_defs import CHESTS
from game.items.chests import Chest
from game.items.consumable_defs import CONSUMABLE_DEFS, DROP
from game.items.drops import ConsumablePickup
from game.render.consumables import consumable_views, slot_rects
from game.render.frame import Renderer
from game.render.registries import PLAY_LAYERS
from game.render.skills import skill_icon_rects
from game.sim.bot import IdleBot, SkilledBot
from game.sim.sim_defs import BOT, BotDef
from game.ui.controls import handle_event
from game.ui.input import CONSUMABLE_NEXT_KEYS, CONSUMABLE_USE_KEYS
from game.world.obstacles import empty_map


class Fixed(random.Random):
    """Un rng que siempre sortea el mismo valor: fuerza drops y recompensas."""

    def __init__(self, value: float) -> None:
        super().__init__(0)
        self.value = value

    def random(self) -> float:
        return self.value


def quiet_state() -> GameState:
    s = GameState(seed=1, store=SaveStore(MemoryStorage()))
    s.set_obstacles(empty_map(s.map_w, s.map_h))
    s.enemies.clear()
    s.gems.clear()
    return s


def dead_enemy(s: GameState, elite: bool) -> Enemy:
    e = s.spawn_enemy("basic")
    assert e is not None
    e.x, e.y = s.player.x + 400, s.player.y
    e.hp = 0
    if elite:
        e.affixes = ("armored",)
    return e


def key(k: int) -> pygame.event.Event:
    return pygame.event.Event(pygame.KEYDOWN, key=k)


# --- Drops de enemigos -------------------------------------------------------------


def test_a_dead_elite_can_drop_a_consumable_but_a_common_one_does_not_at_the_same_roll():
    roll = (DROP.common_chance + DROP.elite_chance) / 2  # entre las dos probabilidades
    s = quiet_state()
    s.rng = Fixed(roll)
    dead_enemy(s, elite=False)
    s.reap_dead()
    assert s.consumable_items == []
    dead_enemy(s, elite=True)
    s.reap_dead()
    assert len(s.consumable_items) == 1
    assert s.consumable_items[0].kind in CONSUMABLE_DEFS


def test_a_drop_never_lands_inside_a_wall():
    from game.world.obstacle_gen import generate  # noqa: PLC0415

    s = quiet_state()
    s.set_obstacles(generate(s.map_w, s.map_h, (s.player.x, s.player.y), random.Random(3)))
    s.rng = Fixed(0.0)
    e = dead_enemy(s, elite=True)
    rect = s.obstacles.rects[0]
    e.x, e.y = rect[0] + rect[2] / 2, rect[1] + rect[3] / 2
    s.reap_dead()
    item = s.consumable_items[0]
    assert not s.obstacles.overlaps(item.x, item.y, item.radius)


def test_the_boss_does_not_drop_consumables():
    s = quiet_state()
    s.restart(10)  # nivel de jefe
    s.rng = Fixed(0.0)
    s.start_boss_fight()
    boss = s.boss
    assert boss is not None
    boss.hp = 0
    s.reap_dead()
    assert s.consumable_items == []


def test_walking_over_a_drop_collects_it():
    s = quiet_state()
    p = s.player
    s.consumable_items.append(ConsumablePickup(p.x, p.y, 1, items_config.ITEM_RADIUS, "tonic"))
    s.update(1 / 60)
    assert s.inventory.count("tonic") == 1 and s.consumable_items == []


def test_the_inventory_is_empty_in_every_new_run():
    s = quiet_state()
    s.inventory.add("oil", 2)
    s.chests.append(Chest(10, 10, 18))
    s.consumable_items.append(ConsumablePickup(0, 0, 1, 10, "oil"))
    s.restart()
    assert s.inventory.count("oil") == 0 and s.chests == [] and s.consumable_items == []


# --- Cofres en la partida ----------------------------------------------------------


def test_touching_a_chest_opens_it_and_gives_consumables():
    s = quiet_state()
    s.rng = Fixed(0.0)  # el primer peso: consumibles
    p = s.player
    s.chests.append(Chest(p.x, p.y, CHESTS.radius))
    s.update(1 / 60)
    assert s.chests == []
    got = len(s.consumable_items) + sum(s.inventory.counts.values())
    assert got == CHESTS.consumables_count


def test_a_far_chest_stays_closed():
    s = quiet_state()
    p = s.player
    s.chests.append(Chest(p.x + 600, p.y, CHESTS.radius))
    s.update(1 / 60)
    assert len(s.chests) == 1


def test_a_chest_can_give_coins_or_a_skill_reward():
    s = quiet_state()
    s.rng = Fixed(0.8)  # monedas
    p = s.player
    s.chests.append(Chest(p.x, p.y, CHESTS.radius))
    s.update(1 / 60)
    assert sum(c.value for c in s.coins) + s.run_coins == CHESTS.coins
    s.rng = Fixed(0.99)  # habilidad
    s.chests.append(Chest(p.x, p.y, CHESTS.radius))
    before = s.skill_reward.pending
    s.update(1 / 60)
    assert s.skill_reward.pending == before + 1


def test_chests_show_up_over_time_but_not_past_the_max():
    s = quiet_state()
    for _ in range(int(CHESTS.interval * 60 * (CHESTS.max_chests + 2)) + 120):
        s.update(1 / 60)
        s.enemies.clear()
        s.player.hp = s.player.max_hp
        assert len(s.chests) <= CHESTS.max_chests
    assert 0 < len(s.chests) <= CHESTS.max_chests
    p = s.player
    for c in s.chests:
        assert not s.obstacles.overlaps(c.x, c.y, c.radius)
        assert (c.x - p.x) ** 2 + (c.y - p.y) ** 2 >= (CHESTS.min_player_distance / 2) ** 2


# --- Teclas ------------------------------------------------------------------------


def test_space_uses_the_selected_consumable_and_tab_switches():
    s = quiet_state()
    s.inventory.add("tonic", 2)
    s.player.hp = 10
    handle_event(s, key(CONSUMABLE_NEXT_KEYS[0]))
    assert s.inventory.selected_kind == "holy_water"
    for _ in range(2):
        handle_event(s, key(CONSUMABLE_NEXT_KEYS[0]))
    assert s.inventory.selected_kind == "tonic"
    handle_event(s, key(CONSUMABLE_USE_KEYS[0]))
    assert s.inventory.count("tonic") == 1 and s.player.hp > 10


def test_space_with_nothing_selected_does_nothing():
    s = quiet_state()
    handle_event(s, key(CONSUMABLE_USE_KEYS[0]))
    assert not s.skill_field.puddles and not s.skill_field.flashes


def test_consumables_cannot_be_used_while_paused():
    s = quiet_state()
    s.inventory.add("flare")
    s.toggle_pause()
    assert not s.use_consumable()
    s.next_consumable()
    assert s.inventory.selected_kind == "flare"
    assert s.inventory.count("flare") == 1


def test_holy_water_from_the_state_leaves_a_puddle_at_the_player():
    s = quiet_state()
    s.inventory.add("holy_water")
    s.inventory.select("holy_water")
    assert s.use_consumable()
    (puddle,) = s.skill_field.puddles
    assert (puddle.x, puddle.y) == (s.player.x, s.player.y) and puddle.kind == "holy"


# --- Bot ---------------------------------------------------------------------------


def crowded(n: int) -> GameState:
    s = quiet_state()
    p = s.player
    s.enemies.extend(Enemy(p.x + 60 + i * 5, p.y, 0, 10, 0, hp=10**6) for i in range(n))
    return s


def test_skilled_bot_drinks_a_tonic_when_low_on_health():
    s = quiet_state()
    s.inventory.add("tonic")
    s.player.hp = int(s.player.max_hp * BOT.tonic_below) - 1
    SkilledBot(BOT).use_consumables(s)
    assert s.inventory.count("tonic") == 0 and s.player.hp > s.player.max_hp * BOT.tonic_below


def test_skilled_bot_keeps_the_tonic_with_enough_health():
    s = quiet_state()
    s.inventory.add("tonic")
    SkilledBot(BOT).use_consumables(s)
    assert s.inventory.count("tonic") == 1


def test_skilled_bot_uses_the_first_crowd_item_it_has_when_surrounded():
    s = crowded(BOT.skill_crowd)
    s.inventory.add("holy_water")
    s.inventory.add("oil")
    SkilledBot(BOT).use_consumables(s)
    assert s.inventory.count("holy_water") == 0 and s.inventory.count("oil") == 1
    s.inventory.add("flare")
    SkilledBot(BOT).use_consumables(s)
    assert s.inventory.count("flare") == 0  # la bengala va antes que el agua


def test_skilled_bot_saves_items_with_few_enemies():
    s = crowded(BOT.skill_crowd - 1)
    s.inventory.add("flare")
    SkilledBot(BOT).use_consumables(s)
    assert s.inventory.count("flare") == 1


def test_idle_bot_never_uses_consumables():
    s = crowded(BOT.skill_crowd + 4)
    s.inventory.add("flare")
    s.inventory.add("tonic")
    s.player.hp = 1
    IdleBot(replace(BOT)).use_consumables(s)
    assert s.inventory.count("flare") == 1 and s.inventory.count("tonic") == 1


def test_bot_definition_rejects_an_unknown_consumable():
    with pytest.raises(ValueError, match="consumible"):
        replace(BOT, crowd_items=("nope",))
    assert isinstance(BOT, BotDef)


# --- Dibujado ----------------------------------------------------------------------


def test_hud_views_show_name_count_and_the_selected_one():
    s = quiet_state()
    s.inventory.add("oil", 3)
    s.inventory.cycle()
    views = consumable_views(s.inventory)
    assert [v.kind for v in views] == list(CONSUMABLE_DEFS)
    oil = next(v for v in views if v.kind == "oil")
    assert oil.name == "Frasco de aceite" and oil.text == "x3" and not oil.empty
    assert [v.selected for v in views] == [False, True, False, False]
    assert next(v for v in views if v.kind == "flare").empty


def test_hud_slots_sit_under_the_skill_icons_without_overlap():
    skills = skill_icon_rects(3)
    slots = slot_rects(len(CONSUMABLE_DEFS))
    assert slots[0].top > max(r.bottom for r in skills) + 16  # entra el nivel de la habilidad
    assert slots[0].left == skills[0].left
    assert all(a.right < b.left for a, b in zip(slots, slots[1:], strict=False))


LAYER_NAMES = (
    "loot",
    "items_ground",
    "projectiles",
    "skill_hud",
    "items_hud",
    "notices",
    "chest_marker",
)


def test_layers_are_registered_in_the_documented_order():
    orders = {name: PLAY_LAYERS.get(name).order for name in LAYER_NAMES}
    assert orders["loot"] < orders["items_ground"] < orders["projectiles"]
    assert orders["skill_hud"] < orders["items_hud"] < orders["notices"]
    assert orders["notices"] < orders["chest_marker"]


@pytest.mark.parametrize("language", ["es", "en"])
def test_render_with_items_chests_and_effects_does_not_crash(language):
    from game import i18n  # noqa: PLC0415

    i18n.set_language(language)
    pygame.init()
    screen = pygame.Surface((config.SCREEN_WIDTH, config.SCREEN_HEIGHT))
    s = quiet_state()
    p = s.player
    s.inventory.add("flare", 2)
    s.inventory.add("holy_water")
    s.chests.extend([Chest(p.x + 100, p.y, 18), Chest(p.x + 2000, p.y, 18)])
    s.consumable_items.extend(
        ConsumablePickup(p.x + 150, p.y + 20 * i, 1, items_config.ITEM_RADIUS, kind)
        for i, kind in enumerate(CONSUMABLE_DEFS)
    )
    r = Renderer()
    r.draw(screen, s)
    for kind in ("flare", "holy_water"):
        s.inventory.select(kind)
        assert s.use_consumable()
        r.draw(screen, s)  # onda de la bengala y charco bendito
    s.update(1 / 60)
    r.draw(screen, s)
    s.touch.active = True
    r.draw(screen, s)  # sin la pista de teclas


def test_controls_text_mentions_the_new_keys_in_both_languages():
    from game import i18n  # noqa: PLC0415

    assert "Espacio" in i18n.t("game.controls") and "Tab" in i18n.t("game.controls")
    i18n.set_language("en")
    assert "Space" in i18n.t("game.controls") and "Tab" in i18n.t("game.controls")
