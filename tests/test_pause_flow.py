"""Reinicio solo al caer, mejoras pendientes y tienda desde la pausa (carta 47)."""

import pygame

from game.core import config
from game.core.save import SaveStore
from game.core.state import GameState
from game.core.storage import MemoryStorage
from game.progression.shop import next_cost
from game.progression.shop_defs import SHOP_DEFS
from game.render.menus import countdown_text
from game.ui.controls import handle_event
from game.ui.menu import PauseOption, Screen
from game.world.game_level import GameLevel

DT = 1 / 60


def key(k: int) -> pygame.event.Event:
    return pygame.event.Event(pygame.KEYDOWN, key=k)


def state(storage: MemoryStorage | None = None) -> GameState:
    return GameState(seed=0, store=SaveStore(storage or MemoryStorage()))


def kill_boss(s: GameState, level: int) -> None:
    s.game_level = GameLevel(level)
    s.start_boss_fight()
    assert s.boss is not None
    s.boss.hp = 0
    s._update_combat(0)


def die(s: GameState) -> None:
    s.player.hp = 0
    s.update(DT)
    assert s.game_over


def wait(s: GameState, seconds: float) -> None:
    for _ in range(round(seconds / DT)):
        s.update(DT)


def level_up(s: GameState) -> None:
    s.experience.add(s.experience.needed - s.experience.xp)


def pause_option(s: GameState, option: PauseOption) -> None:
    """Desde la partida: Esc, elegir la opción y Enter."""
    if not s.paused:
        handle_event(s, key(pygame.K_ESCAPE))
    s.pause_menu.select(s.pause_menu.items.index(option))
    handle_event(s, key(pygame.K_RETURN))


# --- Reinicio automático ------------------------------------------------------------


def test_after_the_delay_the_run_restarts_at_the_checkpoint_with_coins_banked():
    s = state()
    kill_boss(s, 10)
    s.run_coins = 7
    die(s)
    assert s.total_coins == 7
    wait(s, config.RESTART_DELAY - 0.5)
    assert s.game_over  # todavía en la cuenta
    wait(s, 1.0)
    assert s.screen is Screen.PLAYING and s.player.alive
    assert s.game_level.level == 11 and s.run_coins == 0
    assert s.total_coins == 7  # no se deposita dos veces


def test_countdown_text_shows_whole_seconds_left():
    s = state()
    die(s)
    assert countdown_text(s) == f"Reiniciando en {round(config.RESTART_DELAY)}…"
    wait(s, config.RESTART_DELAY - 0.2)
    assert countdown_text(s) == "Reiniciando en 1…"


def test_escape_during_the_countdown_goes_to_the_menu_and_stays_there():
    s = state()
    die(s)
    handle_event(s, key(pygame.K_ESCAPE))
    assert s.screen is Screen.MENU
    wait(s, config.RESTART_DELAY + 1)
    assert s.screen is Screen.MENU


def test_pending_upgrades_survive_death_and_the_automatic_restart():
    s = state()
    level_up(s)
    level_up(s)
    assert s.upgrades.pending == 2
    die(s)
    wait(s, config.RESTART_DELAY + DT)
    assert s.screen is Screen.PLAYING and s.upgrades.pending == 2


# --- Mejoras pendientes -------------------------------------------------------------


def test_level_up_does_not_interrupt_and_adds_a_pending_upgrade():
    s = state()
    level_up(s)
    elapsed = s.elapsed
    s.update(DT, (1, 0))
    assert s.screen is Screen.PLAYING and not s.paused and not s.choosing
    assert s.elapsed > elapsed and s.pending_count == 1


def test_boss_reward_is_pending_too():
    s = state()
    kill_boss(s, 10)
    s.update(DT)
    assert not s.choosing and s.skill_reward.pending == 1 and s.pending_count == 1


def test_pending_upgrades_apply_one_at_a_time_from_the_pause():
    s = state()
    for _ in range(3):
        level_up(s)
    s.update(DT)
    pause_option(s, PauseOption.UPGRADES)
    assert s.choosing and s.paused and s.pending_count == 3
    handle_event(s, key(pygame.K_1))
    assert s.choosing and s.pending_count == 2
    handle_event(s, key(pygame.K_1))
    handle_event(s, key(pygame.K_1))
    assert not s.choosing and s.pending_count == 0
    assert s.paused and sum(s.upgrades.levels.values()) == 3  # vuelve a la pausa


def test_upgrades_option_without_pending_does_nothing():
    s = state()
    pause_option(s, PauseOption.UPGRADES)
    assert s.paused and not s.choosing


def test_escape_while_choosing_goes_back_to_the_pause_and_keeps_the_offer():
    s = state()
    level_up(s)
    pause_option(s, PauseOption.UPGRADES)
    offer = list(s.upgrades.offer or [])
    handle_event(s, key(pygame.K_ESCAPE))
    assert s.paused and not s.choosing and s.pending_count == 1
    pause_option(s, PauseOption.UPGRADES)
    assert s.choosing and s.upgrades.offer == offer  # no se re-sortea


# --- Tienda desde la pausa ----------------------------------------------------------


def test_shop_from_the_pause_returns_to_the_pause():
    s = state()
    pause_option(s, PauseOption.SHOP)
    assert s.screen is Screen.SHOP
    handle_event(s, key(pygame.K_ESCAPE))
    assert s.screen is Screen.PLAYING and s.paused


def test_shop_from_the_pause_back_with_arrows_and_enter_returns_to_the_pause():
    s = state()
    pause_option(s, PauseOption.SHOP)
    handle_event(s, key(pygame.K_UP))  # de la primera fila a "Volver"
    handle_event(s, key(pygame.K_RETURN))
    assert s.screen is Screen.PLAYING and s.paused and not s.shop_in_run


def test_shop_from_the_pause_banks_run_coins_and_a_purchase_applies_now():
    storage = MemoryStorage()
    s = state(storage)
    cost = next_cost(s.profile, "max_hp")
    s.run_coins = cost
    max_hp = s.player.max_hp
    pause_option(s, PauseOption.SHOP)
    assert s.total_coins == cost and s.run_coins == 0
    assert s.summary()["coins"] == cost  # siguen contando como juntadas en la partida
    s.shop.select(s.shop.items.index("max_hp"))
    handle_event(s, key(pygame.K_RETURN))
    assert s.player.max_hp == max_hp + SHOP_DEFS["max_hp"].value
    assert s.total_coins == 0
    assert state(storage).profile.shop_levels == {"max_hp": 1}  # quedó guardado


def test_shop_from_the_menu_still_goes_back_to_the_menu():
    s = state()
    s.show_menu()
    s.open_shop()
    handle_event(s, key(pygame.K_ESCAPE))
    assert s.screen is Screen.MENU


def test_dying_after_the_pause_shop_does_not_bank_coins_twice():
    s = state()
    s.run_coins = 5
    pause_option(s, PauseOption.SHOP)
    handle_event(s, key(pygame.K_ESCAPE))
    handle_event(s, key(pygame.K_ESCAPE))  # sale de la pausa
    s.run_coins = 3
    die(s)
    assert s.total_coins == 8 and s.summary()["coins"] == 8


def test_shop_from_the_pause_needs_the_pause():
    s = state()
    s.run_coins = 4
    s.open_run_shop()  # jugando sin pausa: no abre ni deposita
    assert s.screen is Screen.PLAYING and not s.shop_in_run
    assert s.run_coins == 4 and s.total_coins == 0
