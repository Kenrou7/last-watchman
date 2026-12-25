"""Features nuevas por registro: una opción de menú, una pantalla, una capa y un cartel se
suman desde un módulo propio, sin editar archivos centrales (docs/arquitectura.md)."""

from collections.abc import Iterator
from enum import Enum, auto
from functools import partial

import pygame
import pytest

from game.core.registry import Registry
from game.core.state import GameState
from game.news.news_view import NewsOption
from game.render.frame import Renderer
from game.render.menus import menu_labels
from game.render.registries import PLAY_LAYERS, PLAY_OVERLAYS, SCENE_DRAW, Layer, Overlay
from game.ui.controls import handle_event
from game.ui.menu import MenuOption, Screen
from game.ui.menu_items import MAIN_MENU, MenuItem
from game.ui.menus.analytics import AnalyticsOption
from game.ui.scene_input import SCENE_INPUT


class Extra(Enum):
    """Claves de una feature de prueba, definidas fuera de game/ui/menu.py."""

    OPTION = auto()
    SCREEN = auto()


@pytest.fixture
def screen() -> Iterator[pygame.Surface]:
    pygame.init()
    try:
        yield pygame.display.set_mode((1280, 720))
    finally:
        pygame.quit()


def _record(log: list[str], name: str, *_: object) -> None:
    log.append(name)


def key(k: int) -> pygame.event.Event:
    return pygame.event.Event(pygame.KEYDOWN, key=k)


def test_new_main_menu_option_shows_in_order_with_label_and_action():
    opened: list[GameState] = []
    MAIN_MENU.add(MenuItem(Extra.OPTION, 35, lambda _: "Extra", opened.append))
    try:
        s = GameState()
        s.show_menu()
        assert s.main_menu.items == [
            MenuOption.PLAY,
            MenuOption.SHOP,
            MenuOption.STORY,
            Extra.OPTION,
            MenuOption.TUTORIAL,
            NewsOption.OPEN,
            MenuOption.SAVE_CODE,
            AnalyticsOption.TOGGLE,
            MenuOption.LANGUAGE,
        ]
        assert menu_labels(s)[Extra.OPTION] == "Extra"
        for _ in range(3):
            handle_event(s, key(pygame.K_DOWN))
        handle_event(s, key(pygame.K_RETURN))
        assert opened == [s]
    finally:
        MAIN_MENU.remove(Extra.OPTION)


def test_hidden_option_is_left_out():
    MAIN_MENU.add(MenuItem(Extra.OPTION, 35, lambda _: "Extra", lambda _: None, lambda _: False))
    try:
        s = GameState()
        s.show_menu()
        assert Extra.OPTION not in s.main_menu.items
    finally:
        MAIN_MENU.remove(Extra.OPTION)


def test_new_screen_gets_its_input_and_drawing(screen):
    events: list[int] = []
    drawn: list[Enum] = []
    SCENE_INPUT.register(Extra.SCREEN, lambda s, e: events.append(e.key))
    SCENE_DRAW.register(Extra.SCREEN, lambda r, surf, s: drawn.append(s.screen))
    try:
        s = GameState()
        s.screen = Extra.SCREEN
        handle_event(s, key(pygame.K_a))
        Renderer().draw(screen, s)
        assert events == [pygame.K_a]
        assert drawn == [Extra.SCREEN]
    finally:
        SCENE_INPUT.unregister(Extra.SCREEN)
        SCENE_DRAW.unregister(Extra.SCREEN)


def test_new_layers_draw_in_order_among_the_existing_ones(screen):
    order: list[str] = []
    names = {"top": 1000, "bottom": 5, "middle": 55}  # registrados desordenados a propósito
    for name, z in names.items():
        PLAY_LAYERS.register(name, Layer(z, partial(_record, order, name)))
    try:
        Renderer().draw(screen, GameState())
        assert order == ["bottom", "middle", "top"]
    finally:
        for name in names:
            PLAY_LAYERS.unregister(name)


def test_new_overlay_takes_its_place_in_the_priority(screen):
    drawn: list[str] = []
    overlay = Overlay(25, lambda s: True, lambda r, surf, s: drawn.append("x"))
    PLAY_OVERLAYS.register("extra", overlay)
    try:
        s = GameState()
        Renderer().draw(screen, s)
        assert drawn == ["x"]  # sin pausa ni carteles, el nuevo es el primero activo
        drawn.clear()
        s.toggle_pause()
        Renderer().draw(screen, s)
        assert drawn == []  # la pausa (20) va antes
    finally:
        PLAY_OVERLAYS.unregister("extra")


def test_registry_rejects_duplicates_and_reports_missing_keys():
    reg: Registry[str, int] = Registry("cosa")
    reg.register("a", 1)
    with pytest.raises(ValueError, match="dos veces"):
        reg.register("a", 2)
    with pytest.raises(KeyError, match="sin registrar"):
        reg.get("b")


def test_every_screen_has_input_and_drawing():
    for screen_id in Screen:
        assert screen_id in SCENE_INPUT
        assert screen_id in SCENE_DRAW
