"""Celular: joystick, botones de habilidad y pausa, toques en menús y clics duplicados."""

import math

import pygame
import pytest
from test_controls import choosing_state, game_over_state

from game.core import config
from game.core.state import GameState
from game.entities.enemy import Enemy
from game.i18n import set_language
from game.render.frame import Renderer
from game.ui import ui_config
from game.ui.controls import handle_event
from game.ui.layout import shop_back_rect
from game.ui.menu import Screen
from game.ui.touch import (
    TouchControls,
    hint,
    pause_button_rect,
    skill_button_at,
    skill_button_centers,
)
from game.world.obstacles import empty_map

W, H = config.SCREEN_WIDTH, config.SCREEN_HEIGHT


def finger(kind: int, x: float, y: float, fid: int = 0) -> pygame.event.Event:
    """Evento de dedo en píxeles de la pantalla lógica (SDL los manda normalizados)."""
    return pygame.event.Event(kind, finger_id=fid, x=x / W, y=y / H, dx=0, dy=0, touch_id=0)


def down(x, y, fid=0):
    return finger(pygame.FINGERDOWN, x, y, fid)


def move(x, y, fid=0):
    return finger(pygame.FINGERMOTION, x, y, fid)


def up(x, y, fid=0):
    return finger(pygame.FINGERUP, x, y, fid)


def test_stick_direction_deadzone_and_release():
    s = GameState(seed=0)
    handle_event(s, down(300, 400))
    assert s.touch.active and s.touch.direction() == (0.0, 0.0)
    handle_event(s, move(300 + ui_config.TOUCH_STICK_DEADZONE - 1, 400))
    assert s.touch.direction() == (0.0, 0.0)  # zona muerta
    handle_event(s, move(360, 340))
    dx, dy = s.touch.direction()
    assert dx == pytest.approx(math.sqrt(0.5)) and dy == pytest.approx(-math.sqrt(0.5))
    handle_event(s, up(360, 340))
    assert s.touch.stick is None and s.touch.direction() == (0.0, 0.0)


def test_stick_base_follows_a_long_drag():
    t = TouchControls()
    t.start_stick(1, (100, 100))
    t.move_stick(1, (100 + 3 * ui_config.TOUCH_STICK_RADIUS, 100))
    assert t.stick is not None
    assert t.stick.base == pytest.approx((100 + 2 * ui_config.TOUCH_STICK_RADIUS, 100))
    t.move_stick(1, (100 + 2 * ui_config.TOUCH_STICK_RADIUS - 20, 100))  # vuelve: cambia de lado
    assert t.direction() == pytest.approx((-1.0, 0.0))


def test_other_finger_does_not_steal_the_stick():
    s = GameState(seed=0)
    handle_event(s, down(300, 400, fid=1))
    handle_event(s, down(500, 400, fid=2))
    handle_event(s, move(200, 400, fid=2))
    handle_event(s, up(200, 400, fid=2))
    assert s.touch.stick is not None and s.touch.stick.finger == 1


def test_skill_button_uses_skill_and_does_not_start_stick():
    s = GameState(seed=0)
    s.set_obstacles(empty_map(s.map_w, s.map_h))
    s.enemies.clear()
    s.enemies.append(Enemy(s.player.x + 150, s.player.y, 0, 10, 0, hp=10**6))  # objetivo del rayo
    cx, cy = skill_button_centers(len(s.skills.slots), W, H)[0]
    slot = s.skills.slots[0]
    assert slot is not None and slot.ready
    handle_event(s, down(cx, cy))
    assert not slot.ready and s.touch.stick is None


def test_skill_buttons_do_not_overlap_and_stay_on_screen():
    r = ui_config.TOUCH_SKILL_RADIUS
    for n in range(1, 5):
        centers = skill_button_centers(n, W, H)
        for i, (x, y) in enumerate(centers):
            assert r <= x <= W - r and r <= y <= H - r
            assert skill_button_at((x, y), n, W, H) == i
            for x2, y2 in centers[i + 1 :]:
                assert math.hypot(x - x2, y - y2) > 2 * r
        assert not pause_button_rect(W).collidepoint(centers[-1])


def test_pause_button_pauses_and_choice_goes_back_to_pause():
    s = GameState(seed=0)
    handle_event(s, down(300, 400))  # agarra el joystick
    handle_event(s, down(*pause_button_rect(W).center, fid=1))
    assert s.paused and s.touch.stick is None
    c = choosing_state()
    handle_event(c, down(*pause_button_rect(W).center))
    assert not c.choosing and c.paused


def test_tap_works_as_click_in_pause_menu():
    s = GameState(seed=0)
    s.toggle_pause()
    from game.ui.layout import menu_button_rects

    resume = menu_button_rects(W, H, len(s.pause_menu.items))[0]
    handle_event(s, down(*resume.center))
    assert not s.paused


def test_tap_picks_an_upgrade_card():
    s = choosing_state()
    from game.ui.layout import upgrade_card_rects

    pending = s.pending_count
    card = upgrade_card_rects(W, H, len(s.active_offer.offer or []))[0]
    handle_event(s, down(*card.center))
    assert s.pending_count == pending - 1


def test_browser_click_after_a_tap_is_ignored():
    s = GameState(seed=0)
    s.show_menu()
    handle_event(s, down(10, 10))  # toque en un lugar vacío
    from game.ui.layout import menu_button_rects

    shop = menu_button_rects(W, H, len(s.main_menu.items))[-2]
    click = pygame.event.Event(pygame.MOUSEBUTTONDOWN, pos=shop.center, button=1)
    handle_event(s, click)  # el clic que arma el navegador justo después
    assert s.screen is Screen.MENU
    sdl_click = pygame.event.Event(pygame.MOUSEBUTTONDOWN, pos=shop.center, button=1, touch=True)
    s.touch.last_touch = -100.0
    handle_event(s, sdl_click)  # el que arma SDL viene marcado
    assert s.screen is Screen.MENU


def test_mouse_still_works_without_touch():
    t = TouchControls()
    click = pygame.event.Event(pygame.MOUSEBUTTONDOWN, pos=(1, 1), button=1)
    assert not t.ignores_mouse(click)
    t.touched(now=10.0)
    assert t.ignores_mouse(click, now=10.5)
    assert not t.ignores_mouse(click, now=10.0 + ui_config.TOUCH_MOUSE_GRACE + 0.1)


def test_shop_back_button_closes_the_shop_with_tap_or_click():
    s = GameState(seed=0)
    s.show_menu()
    s.open_shop()
    back = shop_back_rect(W, H, len(s.shop.items))
    handle_event(s, pygame.event.Event(pygame.MOUSEBUTTONDOWN, pos=back.center, button=1))
    assert s.screen is Screen.MENU
    s.open_shop()
    handle_event(s, down(*back.center))
    assert s.screen is Screen.MENU


def test_tap_continues_after_death_only_after_a_moment():
    s = game_over_state()
    handle_event(s, down(640, 360))
    assert s.game_over  # recién caído: no se saltea el resumen
    for _ in range(round((ui_config.GAME_OVER_TAP_GRACE + 0.05) * 60)):
        s.update(1 / 60)
    s.touch.last_touch = -100.0
    handle_event(s, down(640, 360))
    assert not s.game_over


def test_portrait_pauses_and_releases_the_stick():
    s = GameState(seed=0)
    handle_event(s, down(300, 400))
    s.set_portrait(True)
    assert s.paused and s.touch.portrait and s.touch.stick is None
    s.set_portrait(False)
    assert s.paused and not s.touch.portrait  # sigue en pausa hasta que el jugador vuelva


def test_portrait_outside_a_run_does_not_pause():
    s = GameState(seed=0)
    s.show_menu()
    s.set_portrait(True)
    assert s.touch.portrait and not s.paused


@pytest.mark.parametrize("lang", ["es", "en"])
def test_touch_hints_exist_and_differ(lang):
    set_language(lang)
    t = TouchControls()
    keys = [
        "menu.hint",
        "pause.hint",
        "game_over.hint",
        "level_up.hint",
        "boss_reward.hint",
        "skill_level_up.hint",
        "welcome.hint",
        "shop.hint",
        "shop.hint_run",
        "game.controls",
    ]
    desktop = [hint(t, k) for k in keys]
    t.touched()
    assert all(a != b for a, b in zip(desktop, [hint(t, k) for k in keys], strict=True))
    set_language("es")


def test_render_touch_controls_and_rotate_screen():
    pygame.init()
    screen = pygame.Surface((W, H))
    r = Renderer()
    s = GameState(seed=0)
    handle_event(s, down(300, 400))
    handle_event(s, move(380, 400))
    r.draw(screen, s)  # joystick, habilidades y pausa
    s.use_skill(0)
    r.draw(screen, s)  # recarga
    s.set_portrait(True)
    r.draw(screen, s)
    assert screen.get_at((5, 5))[:3] == (9, 14, 18)  # fondo del aviso de girar
