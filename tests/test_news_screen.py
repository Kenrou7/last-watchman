"""Pantalla "Novedades": opción de menú, marca de "nuevo", guardado, entrada y dibujado."""

import json
import logging
from collections.abc import Iterator
from typing import Any

import pygame
import pytest

from game import i18n
from game.core import config
from game.core.save import SAVE_VERSION, SaveData, SaveStore, dump, parse
from game.core.save_code import export_code, import_code
from game.core.state import GameState
from game.core.storage import MemoryStorage
from game.news import news_defs
from game.news.news_defs import latest_news_date, parse_news
from game.news.news_view import NewsOption, NewsScreen
from game.progression.progress import Checkpoint, RunProgress
from game.render.frame import Renderer
from game.render.menus import Fonts, menu_labels
from game.render.news import draw_news
from game.render.text import fits
from game.ui import ui_config
from game.ui.controls import handle_event
from game.ui.layout import main_menu_rects, news_back_rect
from game.ui.menu import Screen
from game.ui.menu_items import MAIN_MENU

NEWER = "2027-01-07"


def newer_news() -> Any:
    """Una salida más nueva que la que viene en el juego, con textos largos para recorrer."""
    text = "palabra " * 40
    changes = [{"tipo": "nuevo", "texto": {"es": text, "en": text}} for _ in range(8)]
    return parse_news([{"fecha": NEWER, "cambios": changes}, *_shipped_raw()])


def _shipped_raw() -> list[dict[str, Any]]:
    return json.loads(news_defs.NEWS_FILE.read_text(encoding="utf-8"))


@pytest.fixture
def new_release(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(news_defs, "NEWS", newer_news())


def key(k: int) -> pygame.event.Event:
    return pygame.event.Event(pygame.KEYDOWN, key=k)


def menu_state(store: SaveStore | None = None) -> GameState:
    state = GameState(seed=0, store=store or SaveStore(MemoryStorage()))
    state.show_menu()
    return state


def news_label(state: GameState) -> str:
    return menu_labels(state)[NewsOption.OPEN]


def with_news_seen(seen: str) -> SaveStore:
    return SaveStore(MemoryStorage(dump(SaveData(news_seen=seen))))


# --- Opción de menú y marca de "nuevo" ------------------------------------------


def test_option_sits_between_tutorial_and_save_code() -> None:
    items = MAIN_MENU.options(menu_state())
    names = [i.name for i in items]
    assert names.index("OPEN") == names.index("TUTORIAL") + 1 == names.index("SAVE_CODE") - 1


def test_new_player_sees_no_mark() -> None:
    state = menu_state()
    assert not state.has_unseen_news
    assert news_label(state) == "Novedades"


def test_mark_shows_when_the_player_has_not_seen_the_latest_news() -> None:
    state = menu_state(with_news_seen(""))
    assert state.has_unseen_news
    assert news_label(state) == "Novedades · ¡nuevo!"
    i18n.set_language("en")
    assert news_label(state) == "What's new · NEW!"


def test_opening_removes_the_mark_and_it_stays_removed_after_reloading(new_release: None) -> None:
    storage = MemoryStorage(dump(SaveData(news_seen="2026-12-25")))
    state = menu_state(SaveStore(storage))
    assert news_label(state).endswith("¡nuevo!")
    state.open_news()
    assert state.screen is NewsScreen.NEWS and state.profile.news_seen == NEWER
    state.show_menu()
    assert news_label(state) == "Novedades"
    assert not menu_state(SaveStore(storage)).has_unseen_news


def test_a_release_newer_than_the_seen_one_brings_the_mark_back(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    state = menu_state()
    assert not state.has_unseen_news
    monkeypatch.setattr(news_defs, "NEWS", newer_news())
    assert state.has_unseen_news


def test_mark_never_opens_the_screen_or_pauses() -> None:
    state = menu_state(with_news_seen(""))
    assert state.screen is Screen.MENU and not state.paused


# --- Guardado y migración ---------------------------------------------------------


def test_new_profile_defaults_to_the_latest_news(new_release: None) -> None:
    assert SaveData().news_seen == NEWER == latest_news_date()


def test_news_seen_roundtrips_and_travels_in_the_save_code() -> None:
    data = SaveData(news_seen="2026-12-25")
    assert SaveStore(MemoryStorage(dump(data))).load().news_seen == "2026-12-25"
    assert import_code(export_code(SaveData(news_seen=""))).news_seen == ""


@pytest.mark.parametrize("bad", [None, 5, "ayer", "2026-13-01", "2026-1-5", ["2026-12-25"]])
def test_corrupt_news_seen_is_replaced_by_the_latest_with_a_warning(
    bad: object, caplog: pytest.LogCaptureFixture
) -> None:
    text = json.dumps({"version": SAVE_VERSION, "coins": 5, "news_seen": bad})
    with caplog.at_level(logging.WARNING):
        data = parse(text)
    assert data.news_seen == latest_news_date() and data.coins == 5
    assert "news_seen" in caplog.text


def test_v9_save_migrates_keeping_progress_and_shows_the_mark() -> None:
    old = SaveData(
        coins=120,
        shop_levels={"damage": 2},
        checkpoint=Checkpoint(10),
        progress=RunProgress(player_level=7, upgrades={"damage": 2}),
        best_level=11,
        intro_seen=True,
        analytics=True,
    )
    raw = json.loads(dump(old))
    del raw["news_seen"]
    raw["version"] = 9

    state = menu_state(SaveStore(MemoryStorage(json.dumps(raw))))
    profile = state.profile
    assert profile.version == SAVE_VERSION == 10 and profile.news_seen == ""
    assert profile.coins == 120 and profile.shop_levels == {"damage": 2}
    assert profile.checkpoint == Checkpoint(10) and profile.best_level == 11
    assert profile.progress is not None and profile.progress.player_level == 7
    assert profile.intro_seen and profile.analytics is True
    assert state.has_unseen_news


# --- Entrada ----------------------------------------------------------------------


def open_screen(new: bool = True) -> GameState:
    state = menu_state()
    state.open_news()
    state.news_view.max_scroll = 40 if new else 0
    return state


def test_escape_and_enter_return_to_the_menu() -> None:
    for k in (pygame.K_ESCAPE, pygame.K_RETURN):
        state = open_screen()
        handle_event(state, key(k))
        assert state.screen is Screen.MENU


def test_menu_option_opens_the_screen_with_the_keyboard() -> None:
    state = menu_state()
    state.main_menu.select(state.main_menu.items.index(NewsOption.OPEN))
    handle_event(state, key(pygame.K_RETURN))
    assert state.screen is NewsScreen.NEWS and state.news_view.scroll == 0


def test_arrows_and_pages_scroll_within_bounds() -> None:
    state = open_screen()
    view = state.news_view
    handle_event(state, key(pygame.K_UP))
    assert view.scroll == 0
    handle_event(state, key(pygame.K_DOWN))
    handle_event(state, key(pygame.K_DOWN))
    assert view.scroll == 2
    handle_event(state, key(pygame.K_PAGEDOWN))
    assert view.scroll == 2 + ui_config.NEWS_VISIBLE_LINES - 1
    handle_event(state, key(pygame.K_PAGEUP))
    assert view.scroll == 2
    for _ in range(10):
        handle_event(state, key(pygame.K_PAGEDOWN))
    assert view.scroll == view.max_scroll


def test_nothing_scrolls_when_everything_fits() -> None:
    state = open_screen(new=False)
    handle_event(state, key(pygame.K_DOWN))
    handle_event(state, pygame.event.Event(pygame.MOUSEWHEEL, x=0, y=-1))
    assert state.news_view.scroll == 0


def test_mouse_wheel_scrolls() -> None:
    state = open_screen()
    handle_event(state, pygame.event.Event(pygame.MOUSEWHEEL, x=0, y=-1))
    assert state.news_view.scroll == ui_config.NEWS_WHEEL_LINES
    handle_event(state, pygame.event.Event(pygame.MOUSEWHEEL, x=0, y=1))
    assert state.news_view.scroll == 0


def test_clicking_back_returns_and_clicking_elsewhere_does_not() -> None:
    state = open_screen()
    handle_event(state, pygame.event.Event(pygame.MOUSEBUTTONDOWN, pos=(5, 5), button=1))
    assert state.screen is NewsScreen.NEWS
    pos = news_back_rect(config.SCREEN_WIDTH).center
    handle_event(state, pygame.event.Event(pygame.MOUSEBUTTONDOWN, pos=pos, button=1))
    assert state.screen is Screen.MENU


def test_tapping_back_with_a_finger_returns() -> None:
    state = open_screen()
    x, y = news_back_rect(config.SCREEN_WIDTH).center
    tap = pygame.event.Event(
        pygame.FINGERDOWN, finger_id=1, x=x / config.SCREEN_WIDTH, y=y / config.SCREEN_HEIGHT
    )
    handle_event(state, tap)
    assert state.screen is Screen.MENU


def test_dragging_scrolls_by_whole_lines() -> None:
    state = open_screen()
    view = state.news_view
    line = ui_config.NEWS_LINE_H
    up = pygame.event.Event(
        pygame.MOUSEMOTION, pos=(600, 300), rel=(0, -line - 5), buttons=(1, 0, 0)
    )
    handle_event(state, up)
    assert view.scroll == 1
    handle_event(
        state,
        pygame.event.Event(pygame.MOUSEMOTION, pos=(600, 300), rel=(0, -10), buttons=(1, 0, 0)),
    )
    assert view.scroll == 1  # 5 + 10 px: todavía no completan otra línea
    handle_event(
        state,
        pygame.event.Event(pygame.MOUSEMOTION, pos=(600, 300), rel=(0, -20), buttons=(1, 0, 0)),
    )
    assert view.scroll == 2
    hover = pygame.event.Event(pygame.MOUSEMOTION, pos=(600, 300), rel=(0, 90), buttons=(0, 0, 0))
    handle_event(state, hover)
    assert view.scroll == 2  # sin botón apretado no arrastra


def test_finger_drag_scrolls_without_walking_the_player() -> None:
    state = open_screen()
    dy = -2.2 * ui_config.NEWS_LINE_H / config.SCREEN_HEIGHT
    move = pygame.event.Event(pygame.FINGERMOTION, finger_id=1, x=0.5, y=0.5, dx=0, dy=dy)
    handle_event(state, move)
    assert state.news_view.scroll == 2 and state.touch.stick is None


# --- Dibujado ---------------------------------------------------------------------


@pytest.fixture(scope="module")
def renderer() -> Iterator[tuple[pygame.Surface, Renderer]]:
    pygame.init()
    screen = pygame.display.set_mode((config.SCREEN_WIDTH, config.SCREEN_HEIGHT))
    yield screen, Renderer()
    pygame.quit()


@pytest.mark.parametrize("lang", sorted(i18n.LANGUAGES))
def test_screen_draws_and_computes_how_far_it_can_scroll(
    renderer: tuple[pygame.Surface, Renderer], lang: str, new_release: None
) -> None:
    i18n.set_language(lang)
    screen, r = renderer
    state = menu_state()
    state.open_news()
    state.news_view.scroll = 10**6  # el dibujado lo lleva al último
    draw_news(screen, state, r.fonts)
    view = state.news_view
    assert view.max_scroll > 0 and view.scroll == view.max_scroll
    state.scroll_news(-(10**6))
    draw_news(screen, state, r.fonts)
    assert view.scroll == 0


def test_shipped_news_fit_in_one_page(renderer: tuple[pygame.Surface, Renderer]) -> None:
    screen, r = renderer
    state = menu_state()
    state.open_news()
    draw_news(screen, state, r.fonts)
    assert state.news_view.max_scroll == 0


@pytest.mark.parametrize("lang", sorted(i18n.LANGUAGES))
def test_menu_labels_and_screen_texts_fit_their_buttons(
    renderer: tuple[pygame.Surface, Renderer], lang: str
) -> None:
    i18n.set_language(lang)
    fonts: Fonts = renderer[1].fonts
    menu_room = main_menu_rects(config.SCREEN_WIDTH, config.SCREEN_HEIGHT, 1)[0].width - 20
    for key_ in ("menu.news", "menu.news_new"):
        assert fits(fonts.mid, i18n.t(key_), menu_room), f"[{lang}] {key_}"
    assert fits(fonts.mid, i18n.t("news.back"), ui_config.NEWS_BACK_BUTTON[0] - 20)
