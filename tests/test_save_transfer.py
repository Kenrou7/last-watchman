"""Pantalla "Guardado": exportar e importar el guardado desde el menú de inicio."""

from collections.abc import Iterator

import pygame
import pytest

from game import i18n
from game.core import clipboard, config
from game.core.save import SaveData, SaveStore
from game.core.save_code import export_code
from game.core.save_transfer_view import SaveAction, SaveScreen, SaveStatus
from game.core.state import GameState
from game.core.storage import MemoryStorage
from game.progression.progress import Checkpoint, RunProgress
from game.render.frame import Renderer
from game.render.save_code import code_lines
from game.tutorial.tutorial import TutorialProgress
from game.ui import ui_config
from game.ui.code_wrap import ELLIPSIS, chars_per_line, wrap_code
from game.ui.controls import handle_event
from game.ui.layout import save_code_rects
from game.ui.menu import MenuOption, Screen
from game.ui.menu_items import OPTIONS_MENU


def key(k: int) -> pygame.event.Event:
    return pygame.event.Event(pygame.KEYDOWN, key=k)


class FakeClipboard:
    """Reemplaza las dos funciones de game/core/clipboard.py: no se toca el portapapeles real."""

    def __init__(self, monkeypatch: pytest.MonkeyPatch) -> None:
        self.copied: list[tuple[str, str]] = []
        self.answer: str | None = None
        self.asked: list[str] = []
        monkeypatch.setattr(clipboard, "copy_text", self._copy)
        monkeypatch.setattr(clipboard, "ask_text", self._ask)

    def _copy(self, text: str, fallback_message: str) -> None:
        self.copied.append((text, fallback_message))

    def _ask(self, message: str) -> str | None:
        self.asked.append(message)
        return self.answer


@pytest.fixture
def fake(monkeypatch: pytest.MonkeyPatch) -> FakeClipboard:
    return FakeClipboard(monkeypatch)


def saved_state(save: SaveData) -> tuple[GameState, MemoryStorage]:
    storage = MemoryStorage()
    store = SaveStore(storage)
    store.save(save)
    s = GameState(seed=0, store=store)
    s.show_menu()
    return s, storage


def other_save() -> SaveData:
    return SaveData(
        coins=99,
        shop_levels={"max_hp": 2},
        checkpoint=Checkpoint(boss_level=10),
        progress=RunProgress(player_level=3),
        language="en",
        intro_seen=True,
        tutorial=TutorialProgress(seen=("you",)),
    )


def test_menu_option_is_visible_and_opens_the_screen():
    s, _ = saved_state(SaveData())
    assert MenuOption.SAVE_CODE in OPTIONS_MENU.options(s)
    s.open_submenu(OPTIONS_MENU, MenuOption.OPTIONS)
    items = s.submenu_menu.items
    assert items.index(MenuOption.LANGUAGE) < items.index(MenuOption.SAVE_CODE)
    s.submenu_menu.select(items.index(MenuOption.SAVE_CODE))
    handle_event(s, key(pygame.K_RETURN))
    assert s.screen is SaveScreen.SAVE_CODE
    assert s.save_transfer.menu.current is SaveAction.EXPORT


def test_escape_goes_back_to_the_menu():
    s, _ = saved_state(SaveData())
    s.open_save_code()
    handle_event(s, key(pygame.K_ESCAPE))
    assert s.screen is Screen.MENU


def test_back_button_goes_back_to_the_menu():
    s, _ = saved_state(SaveData())
    s.open_save_code()
    handle_event(s, key(pygame.K_UP))  # da la vuelta: Volver
    handle_event(s, key(pygame.K_RETURN))
    assert s.screen is Screen.MENU


def test_export_copies_the_code_and_shows_it(fake: FakeClipboard):
    s, _ = saved_state(other_save())
    s.open_save_code()
    handle_event(s, key(pygame.K_RETURN))  # Exportar es la primera opción
    code = export_code(s.profile)
    assert fake.copied == [(code, i18n.t("save_code.copy_prompt"))]
    assert s.save_transfer.code == code
    assert s.save_transfer.status is SaveStatus.EXPORTED


def test_export_works_with_the_mouse(fake: FakeClipboard):
    s, _ = saved_state(SaveData(coins=5))
    s.open_save_code()
    rect = save_code_rects(config.SCREEN_WIDTH, config.SCREEN_HEIGHT, 3)[0]
    handle_event(s, pygame.event.Event(pygame.MOUSEBUTTONDOWN, pos=rect.center, button=1))
    assert len(fake.copied) == 1


def test_import_of_a_valid_code_replaces_the_profile_and_persists_it(fake: FakeClipboard):
    s, storage = saved_state(SaveData(coins=1))
    other = other_save()
    prompt = i18n.t("save_code.paste_prompt")  # antes: el guardado importado cambia el idioma
    fake.answer = export_code(other)
    s.open_save_code()
    s.save_transfer.code = "viejo"
    s.save_transfer.menu.select(1)
    handle_event(s, key(pygame.K_RETURN))
    assert fake.asked == [prompt]
    assert s.profile == other
    assert SaveStore(storage).load() == other
    assert s.save_transfer.status is SaveStatus.IMPORTED
    assert s.save_transfer.code is None
    assert i18n.language() == "en"  # el idioma del guardado importado
    assert s.tutorial.seen == {"you"}


def test_imported_progress_shows_up_in_the_menu(fake: FakeClipboard):
    s, _ = saved_state(SaveData())
    assert MenuOption.CONTINUE not in s.main_menu.items
    fake.answer = export_code(other_save())
    s.open_save_code()
    s.import_save()
    handle_event(s, key(pygame.K_ESCAPE))
    assert s.screen is Screen.MENU
    assert MenuOption.CONTINUE in s.main_menu.items
    assert s.total_coins == 99


def test_invalid_code_changes_nothing(fake: FakeClipboard):
    original = SaveData(coins=5)
    s, storage = saved_state(original)
    before = storage.text
    fake.answer = "LW1:esto-no-es-un-codigo"
    s.open_save_code()
    s.import_save()
    assert s.profile == original
    assert storage.text == before
    assert s.save_transfer.status is SaveStatus.INVALID


def test_cancelled_import_changes_nothing(fake: FakeClipboard):
    original = SaveData(coins=5)
    s, storage = saved_state(original)
    before = storage.text
    fake.answer = None
    s.open_save_code()
    s.import_save()
    assert s.profile == original
    assert storage.text == before
    assert s.save_transfer.status is SaveStatus.CANCELLED


def test_every_status_has_text_in_every_language():
    for code, strings in i18n.LANGUAGES.items():
        for status in SaveStatus:
            assert f"save_code.status.{status.value}" in strings, code


# --- Dibujado y corte del código ------------------------------------------------


@pytest.fixture
def screen() -> Iterator[pygame.Surface]:
    pygame.init()
    try:
        yield pygame.display.set_mode((config.SCREEN_WIDTH, config.SCREEN_HEIGHT))
    finally:
        pygame.quit()


@pytest.mark.parametrize("lang", sorted(i18n.LANGUAGES))
def test_screen_draws_with_status_and_code(screen: pygame.Surface, fake: FakeClipboard, lang: str):
    i18n.set_language(lang)  # conftest restaura el español
    s, _ = saved_state(other_save())
    s.open_save_code()
    s.export_save()
    r = Renderer()
    r.draw(screen, s)
    fake.answer = "basura"
    s.import_save()
    r.draw(screen, s)


def test_long_code_fits_in_the_given_width(screen: pygame.Surface):
    font = Renderer().fonts.small
    code = "LW1:" + "eJxVj" * 400  # más largo que lo que entra en pantalla
    lines = code_lines(code, font)
    assert len(lines) == ui_config.SAVE_CODE_MAX_LINES
    assert lines[-1].endswith(ELLIPSIS)
    assert all(font.size(line)[0] <= ui_config.SAVE_CODE_WIDTH for line in lines)


def test_wrap_code_cuts_in_equal_lines():
    assert wrap_code("abcdefgh", 3) == ["abc", "def", "gh"]
    assert wrap_code("", 3) == []
    assert "".join(wrap_code("abcdefgh", 3)) == "abcdefgh"


def test_wrap_code_marks_the_cut_with_ellipsis():
    assert wrap_code("abcdefghij", 4, max_lines=2) == ["abcd", "e" + ELLIPSIS]
    assert wrap_code("abcdef", 3, max_lines=2) == ["abc", "def"]  # entra justo: sin cortar


def test_wrap_code_rejects_a_zero_width():
    with pytest.raises(ValueError):
        wrap_code("abc", 0)


def test_chars_per_line_scales_with_the_measured_width():
    assert chars_per_line(text_width=200, sample="x" * 20, room=100) == 9  # 100 * 0.95 / 10
    assert chars_per_line(text_width=0, sample="", room=100) == 1
