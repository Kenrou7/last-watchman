"""Intro y final (carta 63): bloqueados los primeros segundos, después S saltea y
Enter, Espacio o clic avanzan un cuadro; otras teclas no hacen nada."""

import pygame
import pytest

from game import i18n
from game.core.save import SaveStore
from game.core.state import GameState
from game.core.storage import MemoryStorage
from game.i18n import t
from game.render.intro import IntroRenderer
from game.story.intro import FINALE, INTRO
from game.ui.controls import handle_event
from game.ui.menu import Screen


def key(code: int) -> pygame.event.Event:
    return pygame.event.Event(pygame.KEYDOWN, key=code)


def click() -> pygame.event.Event:
    return pygame.event.Event(pygame.MOUSEBUTTONDOWN, pos=(10, 10), button=1)


DT = 0.05
S = key(pygame.K_s)
ADVANCE = [key(pygame.K_RETURN), key(pygame.K_SPACE), click()]
OTHERS = [key(pygame.K_LEFT), key(pygame.K_DOWN), key(pygame.K_a), key(pygame.K_ESCAPE)]


def fresh_intro() -> tuple[GameState, MemoryStorage]:
    storage = MemoryStorage()
    s = GameState(seed=0, store=SaveStore(storage))
    s.show_title()
    assert s.screen is Screen.INTRO
    return s, storage


def run(s: GameState, seconds: float) -> None:
    """`update` recorta cada paso a config.MAX_DT: se avanza de a pasos chicos."""
    for _ in range(round(seconds / DT)):
        s.update(DT)


def unlocked_intro() -> tuple[GameState, MemoryStorage]:
    s, storage = fresh_intro()
    run(s, INTRO.lock + DT)  # un paso de más: la suma de pasos no da justo `lock`
    return s, storage


def test_real_story_locks_three_seconds():
    assert INTRO.lock == 3.0 and FINALE.lock == 3.0


@pytest.mark.parametrize("event", [S, *ADVANCE])
def test_nothing_skips_or_advances_during_the_lock(event):
    s, _ = fresh_intro()
    run(s, INTRO.lock - DT)
    handle_event(s, event)
    assert s.screen is Screen.INTRO
    assert s.intro.frame == 0 and not s.intro.finished


def test_s_skips_the_whole_intro_after_the_lock():
    s, storage = unlocked_intro()
    handle_event(s, S)
    assert s.screen is Screen.MENU
    assert SaveStore(storage).load().intro_seen


@pytest.mark.parametrize("event", ADVANCE)
def test_enter_space_or_click_advance_one_frame(event):
    s, _ = unlocked_intro()
    handle_event(s, event)
    assert s.screen is Screen.INTRO
    assert s.intro.frame == 1
    assert s.intro.elapsed == pytest.approx(INTRO.frame_time)  # al principio del cuadro


def test_advancing_past_the_last_frame_goes_to_menu():
    s, _ = unlocked_intro()
    for _ in INTRO.frames:
        assert s.screen is Screen.INTRO
        handle_event(s, key(pygame.K_RETURN))
    assert s.screen is Screen.MENU


@pytest.mark.parametrize("event", OTHERS)
def test_other_keys_neither_skip_nor_advance(event):
    s, _ = unlocked_intro()
    frame = s.intro.frame
    handle_event(s, event)
    assert s.screen is Screen.INTRO and s.intro.frame == frame


def test_replayed_intro_is_locked_again():
    s, _ = unlocked_intro()
    handle_event(s, S)
    s.show_intro()
    handle_event(s, S)
    assert s.screen is Screen.INTRO


def finale_state() -> GameState:
    s = GameState(seed=0, store=SaveStore(MemoryStorage()))
    s.chronicle.finale_pending = True
    s._next_finale()
    assert s.screen is Screen.FINALE
    return s


def test_finale_is_locked_then_s_skips_it():
    s = finale_state()
    handle_event(s, S)
    handle_event(s, click())
    assert s.screen is Screen.FINALE and s.finale.frame == 0
    s.finale.tick(FINALE.lock)
    handle_event(s, click())
    assert s.finale.frame == 1
    handle_event(s, S)
    assert s.screen is Screen.PLAYING


class RecordingFont:
    """Fuente de mentira para el aviso: anota qué textos se dibujan."""

    def __init__(self) -> None:
        self.texts: list[str] = []

    def render(self, text: str, *_: object) -> pygame.Surface:
        self.texts.append(text)
        return pygame.Surface((10, 10))


def test_hint_is_drawn_only_after_the_lock():
    pygame.font.init()
    hint_font = RecordingFont()
    renderer = IntroRenderer(pygame.font.Font(None, 20), hint_font)  # type: ignore[arg-type]
    screen = pygame.Surface((800, 600))
    s, _ = fresh_intro()
    renderer.draw(screen, s.intro)
    assert hint_font.texts == []
    run(s, INTRO.lock + DT)
    renderer.draw(screen, s.intro)
    assert hint_font.texts == [t("intro.hint")]


@pytest.mark.parametrize(
    ("code", "text"), [("es", "S: saltear la historia"), ("en", "S: skip the story")]
)
def test_hint_text_in_both_languages(code, text):
    i18n.set_language(code)
    try:
        assert t("intro.hint") == text
    finally:
        i18n.set_language("es")
