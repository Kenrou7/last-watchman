"""Submenús del menú de inicio (carta 72): Historia y Opciones."""

from collections.abc import Iterator
from enum import Enum, auto

import pygame
import pytest

from game import i18n
from game.core import config
from game.core.save import SaveData, SaveStore, dump
from game.core.state import GameState
from game.core.storage import MemoryStorage
from game.news.news_view import NewsOption
from game.progression.progress import Checkpoint, RunProgress
from game.render.frame import LANTERNS_TOP, Renderer
from game.render.menus import BUTTON_PADDING, menu_labels
from game.render.submenu import draw_submenu
from game.render.text import fits
from game.ui.controls import handle_event
from game.ui.layout import main_menu_rects
from game.ui.menu import MenuOption, PauseOption, Screen
from game.ui.menu_items import MAIN_MENU, OPTIONS_MENU, PAUSE_MENU, STORY_MENU, Menu, MenuItem
from game.ui.menus.analytics import AnalyticsOption
from game.ui.menus.story import StoryOption
from game.ui.menus.volume import OptionsOption
from game.ui.submenu_view import SubmenuOption, SubmenuScreen

W, H = config.SCREEN_WIDTH, config.SCREEN_HEIGHT

STORY_ITEMS = [StoryOption.PROLOGUE, MenuOption.BOOK, SubmenuOption.BACK]
OPTIONS_ITEMS = [
    MenuOption.LANGUAGE,
    OptionsOption.VOLUME,
    MenuOption.TUTORIAL,
    MenuOption.SAVE_CODE,
    AnalyticsOption.TOGGLE,
    SubmenuOption.BACK,
]
# (menú de inicio → opción que abre el submenú, opciones que se ven adentro)
SUBMENUS = {
    "historia": (MenuOption.STORY, STORY_ITEMS),
    "opciones": (MenuOption.OPTIONS, OPTIONS_ITEMS),
}


class Extra(Enum):
    MARKED = auto()


def make_state(*, progress: bool = False, book: tuple[int, ...] = (10, 20)) -> GameState:
    save = SaveData(intro_seen=True, book=book)
    if progress:
        save = SaveData(
            intro_seen=True,
            book=book,
            checkpoint=Checkpoint(10),
            progress=RunProgress(player_level=3),
        )
    s = GameState(seed=0, store=SaveStore(MemoryStorage(dump(save))))
    s.show_menu()
    return s


def key(k: int) -> pygame.event.Event:
    return pygame.event.Event(pygame.KEYDOWN, key=k)


def click(pos: tuple[int, int]) -> pygame.event.Event:
    return pygame.event.Event(pygame.MOUSEBUTTONDOWN, pos=pos, button=1)


def finger(kind: int, pos: tuple[int, int]) -> pygame.event.Event:
    return pygame.event.Event(kind, finger_id=0, x=pos[0] / W, y=pos[1] / H, dx=0, dy=0, touch_id=0)


def button(n: int, index: int) -> tuple[int, int]:
    """Centro del botón `index` de un menú con `n` botones."""
    return main_menu_rects(W, H, n)[index].center


def open_from_main(s: GameState, opener: Enum) -> None:
    """Abre el submenú desde el menú de inicio, con el teclado."""
    s.main_menu.select(s.main_menu.items.index(opener))
    handle_event(s, key(pygame.K_RETURN))


# --- Menú de inicio ----------------------------------------------------------------


def test_main_menu_has_six_options_with_progress_and_five_without() -> None:
    rest = [MenuOption.PLAY, MenuOption.SHOP, MenuOption.STORY, NewsOption.OPEN, MenuOption.OPTIONS]
    assert MAIN_MENU.options(make_state(progress=True)) == [MenuOption.CONTINUE, *rest]
    assert MAIN_MENU.options(make_state()) == rest


@pytest.mark.parametrize("lang", sorted(i18n.LANGUAGES))
def test_parent_options_open_with_an_arrow_in_both_languages(lang: str) -> None:
    i18n.set_language(lang)
    labels = menu_labels(make_state())
    assert labels[MenuOption.STORY] == {"es": "Historia ›", "en": "Story ›"}[lang]
    assert labels[MenuOption.OPTIONS] == {"es": "Opciones ›", "en": "Options ›"}[lang]


def test_arrow_glyph_exists_in_the_game_font() -> None:
    pygame.font.init()
    font = pygame.font.Font(None, config.MID_FONT_SIZE)
    missing = font.metrics("\uffff")[0]
    assert font.metrics("›")[0] != missing


# --- Abrir ---------------------------------------------------------------------------


@pytest.mark.parametrize(("opener", "items"), SUBMENUS.values(), ids=SUBMENUS.keys())
def test_opening_a_submenu_lists_its_options_and_back(opener: Enum, items: list[Enum]) -> None:
    s = make_state()
    open_from_main(s, opener)
    assert s.screen is SubmenuScreen.SUBMENU
    assert s.submenu_menu.items == items
    assert s.submenu_menu.selected == 0


def test_story_without_pages_opens_the_prologue_directly() -> None:
    s = make_state(book=())
    open_from_main(s, MenuOption.STORY)
    assert s.screen is Screen.INTRO


def test_book_option_opens_the_book() -> None:
    s = make_state()
    open_from_main(s, MenuOption.STORY)
    handle_event(s, key(pygame.K_DOWN))
    handle_event(s, key(pygame.K_RETURN))
    assert s.screen is Screen.BOOK


# --- Volver --------------------------------------------------------------------------


def go_back_with_enter(s: GameState) -> None:
    handle_event(s, key(pygame.K_UP))  # da la vuelta: Volver
    assert s.submenu_menu.current is SubmenuOption.BACK
    handle_event(s, key(pygame.K_RETURN))


@pytest.mark.parametrize(
    "go_back",
    [
        go_back_with_enter,
        lambda s: handle_event(s, key(pygame.K_ESCAPE)),
        lambda s: handle_event(s, key(pygame.K_BACKSPACE)),
    ],
    ids=["volver", "esc", "backspace"],
)
@pytest.mark.parametrize(("opener", "_items"), SUBMENUS.values(), ids=SUBMENUS.keys())
def test_back_returns_to_the_menu_on_the_option_that_opened_it(
    opener: MenuOption, _items: list[Enum], go_back
) -> None:
    s = make_state(progress=True)
    open_from_main(s, opener)
    go_back(s)
    assert s.screen is Screen.MENU
    assert s.main_menu.current is opener


def test_clicking_back_returns_to_the_menu() -> None:
    s = make_state()
    open_from_main(s, MenuOption.OPTIONS)
    handle_event(s, click(button(len(OPTIONS_ITEMS), len(OPTIONS_ITEMS) - 1)))
    assert s.screen is Screen.MENU and s.main_menu.current is MenuOption.OPTIONS


# --- Opciones que cambian en el lugar -------------------------------------------------


def test_language_from_options_changes_it_and_stays_in_the_submenu() -> None:
    s = make_state()
    s.apply_language("es")
    open_from_main(s, MenuOption.OPTIONS)
    handle_event(s, key(pygame.K_RETURN))  # Idioma
    assert i18n.language() == "en" and s.profile.language == "en"
    assert s.screen is SubmenuScreen.SUBMENU
    assert s.submenu_menu.current is MenuOption.LANGUAGE


def test_volume_from_options_cycles_it_and_shows_the_same_text_as_the_pause() -> None:
    s = make_state()
    open_from_main(s, MenuOption.OPTIONS)
    handle_event(s, key(pygame.K_DOWN))
    before = s.profile.audio.volume
    handle_event(s, key(pygame.K_RETURN))
    assert s.profile.audio.volume != before
    assert s.screen is SubmenuScreen.SUBMENU
    assert s.submenu_menu.current is OptionsOption.VOLUME and s.submenu_menu.selected == 1
    assert OPTIONS_MENU.labels(s)[OptionsOption.VOLUME] == PAUSE_MENU.labels(s)[PauseOption.VOLUME]


def test_analytics_from_options_toggles_and_stays() -> None:
    s = make_state()
    open_from_main(s, MenuOption.OPTIONS)
    s.submenu_menu.select(OPTIONS_ITEMS.index(AnalyticsOption.TOGGLE))
    handle_event(s, key(pygame.K_RETURN))
    assert s.profile.analytics is True
    assert s.screen is SubmenuScreen.SUBMENU
    assert s.submenu_menu.current is AnalyticsOption.TOGGLE


# --- Atajos del menú de inicio --------------------------------------------------------


def test_main_menu_shortcuts_still_work() -> None:
    s = make_state()
    handle_event(s, key(pygame.K_t))
    assert s.screen is Screen.SHOP
    s.show_menu()
    s.apply_language("es")
    handle_event(s, key(pygame.K_l))
    assert i18n.language() == "en"
    muted = s.profile.audio.muted
    handle_event(s, key(pygame.K_m))
    assert s.profile.audio.muted is not muted


# --- Mouse y toque --------------------------------------------------------------------


def test_click_on_a_submenu_button_activates_it() -> None:
    s = make_state()
    open_from_main(s, MenuOption.STORY)
    handle_event(s, click(button(len(STORY_ITEMS), 1)))
    assert s.screen is Screen.BOOK


def test_hover_selects_a_submenu_button() -> None:
    s = make_state()
    open_from_main(s, MenuOption.STORY)
    handle_event(s, pygame.event.Event(pygame.MOUSEMOTION, pos=button(len(STORY_ITEMS), 1)))
    assert s.submenu_menu.current is MenuOption.BOOK and s.screen is SubmenuScreen.SUBMENU


def test_tap_on_a_submenu_button_activates_it() -> None:
    s = make_state()
    open_from_main(s, MenuOption.STORY)
    pos = button(len(STORY_ITEMS), 1)
    handle_event(s, finger(pygame.FINGERDOWN, pos))
    handle_event(s, finger(pygame.FINGERUP, pos))
    assert s.screen is Screen.BOOK


def test_tap_on_the_parent_option_opens_the_submenu() -> None:
    s = make_state()
    handle_event(s, finger(pygame.FINGERDOWN, button(len(s.main_menu.items), 4)))
    assert s.screen is SubmenuScreen.SUBMENU and s.submenu is OPTIONS_MENU


# --- Marca de "nuevo" -----------------------------------------------------------------


@pytest.fixture
def marked_option() -> Iterator[list[bool]]:
    """Una opción de prueba en Historia: `[marcada, visible]` se cambian desde el test."""
    flags = [True, True]
    STORY_MENU.add(
        MenuItem(
            Extra.MARKED,
            30,
            lambda _: "Extra",
            lambda _: None,
            visible=lambda _: flags[1],
            marked=lambda _: flags[0],
        )
    )
    try:
        yield flags
    finally:
        STORY_MENU.remove(Extra.MARKED)


def test_a_marked_option_inside_marks_the_submenu_and_its_parent_label(
    marked_option: list[bool],
) -> None:
    s = make_state()
    assert STORY_MENU.marked(s)
    assert menu_labels(s)[MenuOption.STORY] == "Historia › · ¡nuevo!"
    i18n.set_language("en")
    assert menu_labels(s)[MenuOption.STORY] == "Story › · NEW!"
    assert not OPTIONS_MENU.marked(s)
    assert menu_labels(s)[MenuOption.OPTIONS] == "Options ›"


def test_a_hidden_or_unmarked_option_does_not_mark(marked_option: list[bool]) -> None:
    s = make_state()
    marked_option[1] = False
    assert not STORY_MENU.marked(s)
    marked_option[:] = [False, True]
    assert not STORY_MENU.marked(s)
    assert menu_labels(s)[MenuOption.STORY] == "Historia ›"


def test_news_option_is_marked_only_with_unseen_news() -> None:
    s = make_state()
    item_marked = MAIN_MENU.marked(s)
    assert item_marked == s.has_unseen_news


def test_menu_without_a_title_cannot_be_a_submenu() -> None:
    from game.ui.submenus import submenu_item

    with pytest.raises(ValueError, match="title_key"):
        submenu_item(Extra.MARKED, 0, Menu("sin título"))


# --- Dibujado ------------------------------------------------------------------------


@pytest.fixture(scope="module")
def renderer() -> Iterator[tuple[pygame.Surface, Renderer]]:
    pygame.init()
    screen = pygame.display.set_mode((W, H))
    yield screen, Renderer()
    pygame.quit()


@pytest.mark.parametrize("touch", [False, True], ids=["teclado", "celular"])
@pytest.mark.parametrize(("opener", "_items"), SUBMENUS.values(), ids=SUBMENUS.keys())
@pytest.mark.parametrize("lang", sorted(i18n.LANGUAGES))
def test_submenu_fits_on_screen(
    renderer: tuple[pygame.Surface, Renderer],
    lang: str,
    opener: MenuOption,
    _items: list[Enum],
    touch: bool,
) -> None:
    i18n.set_language(lang)
    screen, r = renderer
    s = make_state(progress=True)
    s.touch.active = touch
    open_from_main(s, opener)
    screen.fill((0, 0, 0))
    drawn = draw_submenu(screen, s, r.fonts)
    lanterns = r.story.draw_lanterns(screen, s.lanterns, LANTERNS_TOP)
    bounds = screen.get_rect()
    for rect in drawn.all():
        assert bounds.contains(rect), f"{rect} se sale de la pantalla"
    assert drawn.title.top >= lanterns.bottom
    assert drawn.title.bottom <= drawn.buttons.top <= drawn.buttons.bottom <= drawn.hint.top


@pytest.mark.parametrize("lang", sorted(i18n.LANGUAGES))
def test_parent_labels_with_the_new_mark_fit_their_buttons(
    renderer: tuple[pygame.Surface, Renderer], lang: str
) -> None:
    i18n.set_language(lang)
    fonts = renderer[1].fonts
    room = main_menu_rects(W, H, 1)[0].width - BUTTON_PADDING
    for menu in (STORY_MENU, OPTIONS_MENU):
        assert menu.title_key is not None
        label = i18n.t("menu.submenu", name=i18n.t(menu.title_key)) + i18n.t("menu.new_mark")
        assert fits(fonts.mid, label, room) or fits(fonts.small, label, room), label
