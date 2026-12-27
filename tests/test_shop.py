"""Tienda de mejoras permanentes: compra, costos, aplicación y controles."""

import pygame
import pytest

from game.core import config
from game.core.save import SaveData, SaveStore
from game.core.state import GameState
from game.core.storage import MemoryStorage
from game.core.validation import DefinitionError
from game.entities import entity_config
from game.entities.player import Player
from game.progression.shop import apply_permanent, buy, can_buy, level_of, next_cost
from game.progression.shop_defs import SHOP_DEFS, ShopItemDef
from game.progression.upgrades import Modifiers
from game.ui.controls import handle_event
from game.ui.layout import shop_back_rect, shop_row_rects
from game.ui.menu import Screen
from game.ui.numbers import compact
from game.ui.shop_nav import back_selected


def key(k: int) -> pygame.event.Event:
    return pygame.event.Event(pygame.KEYDOWN, key=k)


def game_over_state(coins: int = 0, storage: MemoryStorage | None = None) -> GameState:
    s = GameState(seed=0, store=SaveStore(storage or MemoryStorage()))
    s.profile.coins = coins
    s.player.hp = 0
    s.update(1 / 60)
    assert s.game_over
    return s


# --- Compra -------------------------------------------------------------------


def test_buy_spends_coins_and_levels_up():
    data = SaveData(coins=100)
    cost = next_cost(data, "damage")
    assert cost == SHOP_DEFS["damage"].base_cost
    assert buy(data, "damage")
    assert data.coins == 100 - cost
    assert level_of(data, "damage") == 1


def test_cannot_buy_without_enough_coins():
    cost = SHOP_DEFS["max_hp"].base_cost
    data = SaveData(coins=cost - 1)
    assert not can_buy(data, "max_hp")
    assert not buy(data, "max_hp")
    assert data == SaveData(coins=cost - 1)


def test_cost_grows_with_level_forever():
    costs = []
    data = SaveData(coins=10**9)
    for _ in range(10):  # pasado el viejo tope de 5
        costs.append(next_cost(data, "pickup"))
        assert buy(data, "pickup")
    assert level_of(data, "pickup") == 10
    assert costs == sorted(costs) and costs[0] < costs[-1]


@pytest.mark.parametrize("item_id", list(SHOP_DEFS))
def test_high_level_cost_is_exact_integer(item_id):
    d = SHOP_DEFS[item_id]
    cost = next_cost(SaveData(shop_levels={item_id: 50}), item_id)
    assert isinstance(cost, int)
    assert cost == round(d.base_cost * d.cost_growth**50)
    # mucho más alto que lo alcanzable: sigue siendo un entero, sin overflow
    assert isinstance(next_cost(SaveData(shop_levels={item_id: 1000}), item_id), int)


def test_buying_past_level_five_adds_full_value():
    d = SHOP_DEFS["damage"]
    data = SaveData(coins=10**9, shop_levels={"damage": 5})
    cost = next_cost(data, "damage")
    assert buy(data, "damage")
    assert data.shop_levels["damage"] == 6
    assert data.coins == 10**9 - cost
    mods = Modifiers()
    apply_permanent(data, Player(0, 0, entity_config.PLAYER_SPEED, 16), mods)
    assert mods.damage_mult == pytest.approx(1 + 6 * d.value)


def test_high_levels_in_save_are_kept_on_reload():
    storage = MemoryStorage()
    levels = {item_id: 50 for item_id in SHOP_DEFS}
    SaveStore(storage).save(SaveData(coins=3, shop_levels=levels))
    loaded = SaveStore(storage).load()
    assert loaded.shop_levels == levels
    assert all(level_of(loaded, item_id) == 50 for item_id in SHOP_DEFS)


def test_invalid_definition_fails_on_load():
    with pytest.raises(DefinitionError):
        ShopItemDef("damage_mult", 0.1, base_cost=0, cost_growth=1.5)
    with pytest.raises(DefinitionError):
        ShopItemDef("damage_mult", 0.1, base_cost=10, cost_growth=0.5)


# --- Aplicar al empezar la partida --------------------------------------------


def test_apply_permanent_upgrades():
    p = Player(0, 0, entity_config.PLAYER_SPEED, 16, max_hp=100)
    mods = Modifiers()
    data = SaveData(shop_levels={"max_hp": 2, "damage": 1, "move_speed": 1, "pickup": 3})
    apply_permanent(data, p, mods)
    assert p.max_hp == p.hp == 100 + 2 * SHOP_DEFS["max_hp"].value
    assert mods.damage_mult == pytest.approx(1 + SHOP_DEFS["damage"].value)
    assert p.speed == pytest.approx(
        entity_config.PLAYER_SPEED * (1 + SHOP_DEFS["move_speed"].value)
    )
    assert mods.pickup_mult == pytest.approx(1 + 3 * SHOP_DEFS["pickup"].value)


def test_apply_permanent_at_level_50_adds_full_value_per_level():
    p = Player(0, 0, entity_config.PLAYER_SPEED, 16, max_hp=100)
    mods = Modifiers()
    apply_permanent(SaveData(shop_levels={item_id: 50 for item_id in SHOP_DEFS}), p, mods)
    assert p.max_hp == p.hp == 100 + 50 * SHOP_DEFS["max_hp"].value
    assert mods.damage_mult == pytest.approx(1 + 50 * SHOP_DEFS["damage"].value)
    assert p.speed == pytest.approx(
        entity_config.PLAYER_SPEED * (1 + 50 * SHOP_DEFS["move_speed"].value)
    )
    assert mods.pickup_mult == pytest.approx(1 + 50 * SHOP_DEFS["pickup"].value)


def test_run_with_level_50_upgrades_stays_inside_map():
    storage = MemoryStorage()
    SaveStore(storage).save(SaveData(shop_levels={item_id: 50 for item_id in SHOP_DEFS}))
    s = GameState(seed=0, store=SaveStore(storage))
    for frame in range(300):
        direction = (1.0, 0.3) if frame < 150 else (-0.4, -1.0)
        s.update(config.MAX_DT, direction)
        p = s.player
        assert p.radius <= p.x <= s.map_w - p.radius
        assert p.radius <= p.y <= s.map_h - p.radius
        assert not s.obstacles.overlaps(p.x, p.y, p.radius - 1)


def test_purchases_apply_on_restart_and_after_reload():
    storage = MemoryStorage()
    s = game_over_state(coins=100, storage=storage)
    assert s.buy_permanent("max_hp")
    s.restart()
    expected = entity_config.PLAYER_MAX_HP + SHOP_DEFS["max_hp"].value
    assert s.player.max_hp == expected
    reloaded = GameState(seed=0, store=SaveStore(storage))
    assert reloaded.player.max_hp == expected
    assert reloaded.total_coins == 100 - SHOP_DEFS["max_hp"].base_cost


def test_failed_purchase_does_not_save():
    storage = MemoryStorage()
    s = game_over_state(coins=0, storage=storage)
    before = storage.text
    assert not s.buy_permanent("damage")
    assert storage.text == before


# --- Controles ----------------------------------------------------------------


def test_t_opens_shop_from_game_over_and_esc_goes_to_menu():
    s = game_over_state()
    handle_event(s, key(pygame.K_t))
    assert s.screen is Screen.SHOP
    handle_event(s, key(pygame.K_r))  # en la tienda R no reinicia
    assert s.screen is Screen.SHOP
    handle_event(s, key(pygame.K_ESCAPE))
    assert s.screen is Screen.MENU


def test_shop_keys_select_and_buy():
    s = game_over_state(coins=1000)
    handle_event(s, key(pygame.K_t))
    handle_event(s, key(pygame.K_2))
    assert level_of(s.profile, s.shop.items[1]) == 1
    handle_event(s, key(pygame.K_DOWN))
    assert s.shop.selected == 2
    handle_event(s, key(pygame.K_RETURN))
    assert level_of(s.profile, s.shop.items[2]) == 1
    assert s.screen is Screen.SHOP  # Enter compra, no reinicia


def test_shop_mouse_click_buys_row():
    s = game_over_state(coins=1000)
    handle_event(s, key(pygame.K_t))
    rect = shop_row_rects(config.SCREEN_WIDTH, config.SCREEN_HEIGHT, len(s.shop.items))[3]
    handle_event(s, pygame.event.Event(pygame.MOUSEMOTION, pos=rect.center))
    assert s.shop.selected == 3
    handle_event(s, pygame.event.Event(pygame.MOUSEBUTTONDOWN, pos=rect.center, button=1))
    assert level_of(s.profile, s.shop.items[3]) == 1


def test_arrows_reach_back_both_ways_and_enter_goes_to_menu():
    s = game_over_state()
    handle_event(s, key(pygame.K_t))
    handle_event(s, key(pygame.K_UP))  # desde la primera fila, arriba va a "Volver"
    assert back_selected(s.shop)
    handle_event(s, key(pygame.K_DOWN))  # y abajo da la vuelta a la primera
    assert s.shop.selected == 0
    for _ in s.shop.items:
        handle_event(s, key(pygame.K_DOWN))
    assert back_selected(s.shop)
    handle_event(s, key(pygame.K_RETURN))
    assert s.screen is Screen.MENU


def test_space_on_back_does_not_buy():
    s = game_over_state(coins=1000)
    handle_event(s, key(pygame.K_t))
    handle_event(s, key(pygame.K_UP))
    handle_event(s, key(pygame.K_SPACE))
    assert s.screen is Screen.MENU
    assert s.total_coins == 1000
    assert all(level_of(s.profile, item) == 0 for item in s.shop.items)


def test_hover_selects_back_and_click_closes():
    s = game_over_state()
    handle_event(s, key(pygame.K_t))
    rect = shop_back_rect(config.SCREEN_WIDTH, config.SCREEN_HEIGHT, len(s.shop.items))
    handle_event(s, pygame.event.Event(pygame.MOUSEMOTION, pos=rect.center))
    assert back_selected(s.shop)
    handle_event(s, pygame.event.Event(pygame.MOUSEBUTTONDOWN, pos=rect.center, button=1))
    assert s.screen is Screen.MENU


def test_number_key_after_back_selected_buys_that_row():
    s = game_over_state(coins=1000)
    handle_event(s, key(pygame.K_t))
    handle_event(s, key(pygame.K_UP))
    handle_event(s, key(pygame.K_1))
    assert s.shop.selected == 0
    assert level_of(s.profile, s.shop.items[0]) == 1


def test_reopening_shop_starts_on_first_row():
    s = game_over_state()
    handle_event(s, key(pygame.K_t))
    handle_event(s, key(pygame.K_UP))
    handle_event(s, key(pygame.K_RETURN))
    s.open_shop()
    assert s.shop.selected == 0


def test_render_shop_with_back_selected_does_not_crash():
    from game.render.frame import Renderer

    pygame.init()
    try:
        screen = pygame.display.set_mode((config.SCREEN_WIDTH, config.SCREEN_HEIGHT))
        s = game_over_state()
        s.open_shop()
        s.shop.select(len(s.shop.items))
        Renderer().draw(screen, s)
    finally:
        pygame.quit()


def test_restart_leaves_shop():
    s = game_over_state()
    s.open_shop()
    s.restart()
    assert s.screen is Screen.PLAYING


def test_render_shop_does_not_crash():
    from game.render.frame import Renderer

    pygame.init()
    try:
        screen = pygame.display.set_mode((config.SCREEN_WIDTH, config.SCREEN_HEIGHT))
        s = game_over_state(coins=30)
        s.profile.shop_levels["pickup"] = 50
        s.open_shop()
        Renderer().draw(screen, s)
    finally:
        pygame.quit()


def test_shop_row_shows_level_without_max_and_compact_cost():
    from game.render.shop import shop_row_lines

    s = game_over_state()
    s.profile.shop_levels["damage"] = 50
    _, bottom = shop_row_lines(s, "damage")
    assert bottom.startswith("Nivel 50 ")
    assert "/" not in bottom
    assert bottom.endswith("Costo: " + compact(next_cost(s.profile, "damage")))
    assert len(bottom) < 30  # entra en la fila
