"""Tienda de mejoras permanentes: compra, costos, aplicación y controles."""

import pygame
import pytest

from game import config
from game.controls import handle_event
from game.menu import Screen
from game.player import Player
from game.save import MemoryStorage, SaveData, SaveStore
from game.shop import apply_permanent, buy, can_buy, level_of, next_cost
from game.shop_defs import SHOP_DEFS, ShopItemDef
from game.state import GameState
from game.ui import shop_row_rects
from game.upgrades import Modifiers
from game.validation import DefinitionError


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


def test_cost_grows_with_level():
    costs = []
    data = SaveData(coins=10_000)
    while (cost := next_cost(data, "pickup")) is not None:
        costs.append(cost)
        assert buy(data, "pickup")
    assert len(costs) == SHOP_DEFS["pickup"].max_level
    assert costs == sorted(costs) and costs[0] < costs[-1]


def test_cannot_buy_past_max_level():
    d = SHOP_DEFS["move_speed"]
    data = SaveData(coins=10_000, shop_levels={"move_speed": d.max_level})
    assert next_cost(data, "move_speed") is None
    assert not buy(data, "move_speed")
    assert data.coins == 10_000


def test_levels_over_max_in_old_save_are_capped():
    d = SHOP_DEFS["damage"]
    assert level_of(SaveData(shop_levels={"damage": d.max_level + 3}), "damage") == d.max_level


def test_invalid_definition_fails_on_load():
    with pytest.raises(DefinitionError):
        ShopItemDef("x", "x", "damage_mult", 0.1, 3, base_cost=0, cost_growth=1.5)
    with pytest.raises(DefinitionError):
        ShopItemDef("x", "x", "damage_mult", 0.1, 3, base_cost=10, cost_growth=0.5)


# --- Aplicar al empezar la partida --------------------------------------------


def test_apply_permanent_upgrades():
    p = Player(0, 0, config.PLAYER_SPEED, 16, max_hp=100)
    mods = Modifiers()
    data = SaveData(shop_levels={"max_hp": 2, "damage": 1, "move_speed": 1, "pickup": 3})
    apply_permanent(data, p, mods)
    assert p.max_hp == p.hp == 100 + 2 * SHOP_DEFS["max_hp"].value
    assert mods.damage_mult == pytest.approx(1 + SHOP_DEFS["damage"].value)
    assert p.speed == pytest.approx(config.PLAYER_SPEED * (1 + SHOP_DEFS["move_speed"].value))
    assert mods.pickup_mult == pytest.approx(1 + 3 * SHOP_DEFS["pickup"].value)


def test_purchases_apply_on_restart_and_after_reload():
    storage = MemoryStorage()
    s = game_over_state(coins=100, storage=storage)
    assert s.buy_permanent("max_hp")
    s.restart()
    expected = config.PLAYER_MAX_HP + SHOP_DEFS["max_hp"].value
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


def test_restart_leaves_shop():
    s = game_over_state()
    s.open_shop()
    s.restart()
    assert s.screen is Screen.PLAYING


def test_render_shop_does_not_crash():
    from game.render import Renderer

    pygame.init()
    try:
        screen = pygame.display.set_mode((config.SCREEN_WIDTH, config.SCREEN_HEIGHT))
        s = game_over_state(coins=30)
        s.profile.shop_levels["pickup"] = SHOP_DEFS["pickup"].max_level
        s.open_shop()
        Renderer().draw(screen, s)
    finally:
        pygame.quit()
