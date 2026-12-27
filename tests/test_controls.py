"""Controles: eventos que no corresponden al menú abierto no cambian el estado."""

import pygame

from game.core.save import SaveStore
from game.core.state import GameState
from game.core.storage import MemoryStorage
from game.ui.controls import handle_event
from game.ui.menu import Screen


def key(k: int) -> pygame.event.Event:
    return pygame.event.Event(pygame.KEYDOWN, key=k)


def game_over_state(coins: int = 0) -> GameState:
    s = GameState(seed=0, store=SaveStore(MemoryStorage()))
    s.profile.coins = coins
    s.player.hp = 0
    s.update(1 / 60)
    assert s.game_over
    return s


def choosing_state() -> GameState:
    s = GameState(seed=0)
    s.experience.add(s.experience.needed - s.experience.xp)
    s.update(1 / 60)
    s.toggle_pause()
    s.open_pending()
    assert s.choosing
    return s


def test_quit_event_stops_game_in_any_screen():
    for s in (GameState(seed=0), game_over_state(), choosing_state()):
        handle_event(s, pygame.event.Event(pygame.QUIT))
        assert not s.running


def test_game_over_ignores_unrelated_keys_and_mouse():
    s = game_over_state()
    handle_event(s, key(pygame.K_q))
    handle_event(s, pygame.event.Event(pygame.MOUSEBUTTONDOWN, pos=(0, 0), button=1))
    assert s.screen is Screen.GAME_OVER


def test_shop_up_moves_selection_back_and_wraps():
    s = game_over_state()
    handle_event(s, key(pygame.K_t))
    assert s.shop.selected == 0
    handle_event(s, key(pygame.K_UP))  # arriba de la primera fila está "Volver"
    assert s.shop.selected == len(s.shop.items)
    handle_event(s, key(pygame.K_UP))
    assert s.shop.selected == len(s.shop.items) - 1
    handle_event(s, key(pygame.K_DOWN))
    handle_event(s, key(pygame.K_DOWN))
    assert s.shop.selected == 0


def test_shop_ignores_unrelated_events():
    s = game_over_state(coins=1000)
    handle_event(s, key(pygame.K_t))
    before = (s.profile.coins, dict(s.profile.shop_levels), s.shop.selected)
    handle_event(s, key(pygame.K_q))
    handle_event(s, pygame.event.Event(pygame.KEYUP, key=pygame.K_RETURN))
    assert s.screen is Screen.SHOP
    assert (s.profile.coins, dict(s.profile.shop_levels), s.shop.selected) == before


def test_choice_ignores_unrelated_keys():
    s = choosing_state()
    offer = list(s.upgrades.offer or [])
    handle_event(s, key(pygame.K_q))
    assert s.choosing and s.upgrades.offer == offer and s.upgrades.selected == 0


def test_choice_number_beyond_offer_does_nothing():
    s = choosing_state()
    s.upgrades.offer = (s.upgrades.offer or [])[:2]
    handle_event(s, key(pygame.K_3))
    assert s.choosing and s.upgrades.pending == 1


def test_restart_key_on_game_over_continues_the_run():
    s = game_over_state()
    handle_event(s, key(pygame.K_r))
    assert s.screen is Screen.PLAYING
    assert not s.game_over and s.player.alive and s.elapsed == 0


def test_welcome_ignores_other_keys_and_closes_with_left_click():
    s = GameState(seed=0, store=SaveStore(MemoryStorage()))
    s.welcome_bosses = 1
    handle_event(s, key(pygame.K_q))  # habilidad: no se usa ni cierra la bienvenida
    handle_event(s, key(pygame.K_ESCAPE))  # pausa: tampoco
    handle_event(s, pygame.event.Event(pygame.MOUSEBUTTONDOWN, pos=(0, 0), button=3))
    handle_event(s, pygame.event.Event(pygame.MOUSEBUTTONUP, pos=(0, 0), button=1))
    assert s.welcoming and not s.paused
    handle_event(s, pygame.event.Event(pygame.MOUSEBUTTONDOWN, pos=(0, 0), button=1))
    assert not s.welcoming


def test_playing_ignores_keys_that_are_not_pause():
    s = GameState(seed=0)
    handle_event(s, key(pygame.K_k))  # Q y E son habilidades
    assert s.screen is Screen.PLAYING and not s.paused and not s.choosing
