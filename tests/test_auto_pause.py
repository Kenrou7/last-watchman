"""Pausa automática al salir de la partida y P como pausa visible (carta 69)."""

import pygame
import pytest

from game.core.state import GameState
from game.i18n import set_language, t
from game.ui import auto_pause, ui_config
from game.ui.auto_pause import FOCUS_LOST_EVENTS, AutoPause
from game.ui.controls import handle_event
from game.ui.menu import PauseOption, Screen


def key(k: int) -> pygame.event.Event:
    return pygame.event.Event(pygame.KEYDOWN, key=k)


def playing() -> GameState:
    s = GameState(seed=0)
    assert s.in_play
    return s


def test_focus_loss_pauses_a_running_game() -> None:
    s = playing()
    s.pause_for_focus_loss(now=10.0)
    assert s.paused
    assert s.screen is Screen.PLAYING


def test_focus_loss_is_idempotent() -> None:
    """Varias salidas seguidas (blur + visibilitychange): la pausa queda, no se alterna."""
    s = playing()
    s.pause_for_focus_loss(now=10.0)
    s.pause_for_focus_loss(now=10.1)
    assert s.paused


def test_focus_loss_in_menu_does_nothing() -> None:
    s = playing()
    s.show_menu()
    s.pause_for_focus_loss(now=10.0)
    assert s.screen is Screen.MENU
    assert not s.paused


def choosing_upgrade() -> GameState:
    """Una mejora pendiente abierta desde la pausa."""
    s = playing()
    s.experience.add(s.experience.needed - s.experience.xp)
    s.update(1 / 60)
    handle_event(s, key(pygame.K_p))
    s.pause_menu.select(s.pause_menu.items.index(PauseOption.UPGRADES))
    handle_event(s, key(pygame.K_RETURN))
    assert s.choosing
    return s


def test_focus_loss_while_choosing_upgrades_does_nothing() -> None:
    s = choosing_upgrade()
    s.pause_for_focus_loss(now=10.0)
    assert s.choosing
    assert s.auto_pause.paused_at < 10.0


def test_focus_loss_in_the_shop_does_nothing() -> None:
    s = playing()
    handle_event(s, key(pygame.K_p))
    s.open_run_shop()
    s.pause_for_focus_loss(now=10.0)
    assert s.screen is Screen.SHOP
    assert s.auto_pause.paused_at < 10.0


def test_returning_keeps_the_game_paused() -> None:
    """Al volver no se reanuda sola: el jugador decide cuándo."""
    s = playing()
    s.pause_for_focus_loss(now=10.0)
    s.update(1 / 60)
    assert s.paused


@pytest.mark.parametrize("etype", FOCUS_LOST_EVENTS)
def test_window_events_pause(etype: int) -> None:
    s = playing()
    handle_event(s, pygame.event.Event(etype))
    assert s.paused


def test_window_focus_lost_in_menu_does_nothing() -> None:
    s = playing()
    s.show_menu()
    handle_event(s, pygame.event.Event(pygame.WINDOWFOCUSLOST))
    assert s.screen is Screen.MENU


def test_escape_that_left_fullscreen_does_not_unpause() -> None:
    """Esc sale de pantalla completa (pausa automática) y además llega como tecla."""
    s = playing()
    s.pause_for_focus_loss()
    handle_event(s, key(pygame.K_ESCAPE))
    assert s.paused


def test_escape_before_fullscreen_exit_pauses_once() -> None:
    """Si la tecla llega antes que la salida, pausa la tecla y la salida no la deshace."""
    s = playing()
    handle_event(s, key(pygame.K_ESCAPE))
    s.pause_for_focus_loss()
    assert s.paused


def test_escape_after_grace_resumes() -> None:
    guard = AutoPause()
    guard.mark(now=10.0)
    esc = key(pygame.K_ESCAPE)
    assert guard.swallows(esc, now=10.0 + ui_config.AUTO_PAUSE_ESC_GRACE / 2)
    assert not guard.swallows(esc, now=10.0 + ui_config.AUTO_PAUSE_ESC_GRACE)


def test_p_is_never_swallowed() -> None:
    """P no sale de pantalla completa: siempre alterna la pausa."""
    s = playing()
    s.pause_for_focus_loss()
    handle_event(s, key(pygame.K_p))
    assert not s.paused


def test_p_pauses_and_resumes() -> None:
    s = playing()
    handle_event(s, key(pygame.K_p))
    assert s.paused
    handle_event(s, key(pygame.K_p))
    assert not s.paused


def test_no_guard_before_any_auto_pause() -> None:
    assert not AutoPause().swallows(key(pygame.K_ESCAPE), now=0.0)


def test_web_watch_is_inert_on_desktop() -> None:
    auto_pause.install_web_watch()
    assert auto_pause.web_left() is False


@pytest.mark.parametrize("lang", ["es", "en"])
@pytest.mark.parametrize(
    "text_key",
    ["game.controls", "pause.hint", "tutorial.level_up", "tutorial.coin_pause", "level_up.hint"],
)
def test_texts_show_p_as_pause(lang: str, text_key: str) -> None:
    set_language(lang)  # conftest vuelve a español después de cada test
    assert ("P o Esc" if lang == "es" else "P or Esc") in t(text_key)
