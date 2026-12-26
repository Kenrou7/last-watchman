"""Ningún texto se sale de su recuadro (carta 54), con las fuentes reales y en todos los idiomas.

Si algo no entra, se acorta el texto en game/i18n: nunca se achica la letra.
"""

import random

import pygame
import pytest

from game import i18n
from game.core import config
from game.core.save import SaveData, SaveStore, dump
from game.core.state import GameState
from game.core.storage import MemoryStorage
from game.i18n import LANGUAGES
from game.progression.blessing_defs import BLESSING_DEFS
from game.progression.blessings import Blessings
from game.progression.progress import Checkpoint, RunProgress
from game.progression.shop_defs import SHOP_DEFS
from game.progression.upgrade_defs import FILLER_DEFS, UPGRADE_DEFS
from game.progression.upgrades import CardText, card_text
from game.render.menus import BUTTON_PADDING, Fonts
from game.render.offer_cards import OfferCardRenderer, card_layout, card_width
from game.render.shop import shop_row_lines
from game.render.skills import WELCOME_ROW_H, welcome_view
from game.render.story import PAGE_PADDING, PAGE_WIDTH, StoryRenderer
from game.render.text import fits, wrap_text
from game.skills.reward import LEARN, UPGRADE, SkillReward
from game.skills.skill_defs import SKILL_DEFS
from game.skills.slots import SkillSlots
from game.story.chronicle import page_text_key
from game.story.story_defs import STORY
from game.ui import ui_config
from game.ui.layout import main_menu_rects, menu_button_rects
from game.ui.menu_items import CONFIRM_MENU, MAIN_MENU, OPTIONS_MENU, PAUSE_MENU, STORY_MENU

SCREEN = (config.SCREEN_WIDTH, config.SCREEN_HEIGHT)
MAX_SKILL_LEVEL = 15
SCREEN_MARGIN = 20  # px mínimos entre un texto y el borde de la pantalla


@pytest.fixture(scope="module")
def fonts() -> Fonts:
    pygame.font.init()
    return Fonts(
        pygame.font.Font(None, config.FONT_SIZE),
        pygame.font.Font(None, config.MID_FONT_SIZE),
        pygame.font.Font(None, config.BIG_FONT_SIZE),
    )


@pytest.fixture(params=sorted(LANGUAGES))
def lang(request: pytest.FixtureRequest) -> str:
    i18n.set_language(request.param)  # conftest restaura el español
    return request.param


def all_cards() -> list[CardText]:
    """Las tarjetas de todo lo que se ofrece, en el idioma activo."""
    cards = [card_text(fid, {}) for fid in FILLER_DEFS]
    for uid, d in UPGRADE_DEFS.items():
        levels = {1, d.max_level, d.max_level + 1}  # nivel 1, el último y pasado el techo blando
        if d.hard_max_level:
            levels.add(d.hard_max_level)
        cards += [card_text(uid, {uid: lv - 1}) for lv in sorted(levels)]
    blessings = Blessings(random.Random(0))
    for bid in BLESSING_DEFS:
        cards.append(blessings.card(bid))  # sin tenerla
        blessings.owned.append(bid)
        cards.append(blessings.card(bid))  # ya la tengo
    slots = SkillSlots()
    reward = SkillReward(random.Random(0), slots)
    for sid in SKILL_DEFS:
        cards.append(reward.card(LEARN + sid))
        slots.learn(sid)
        for _ in range(MAX_SKILL_LEVEL):
            cards.append(reward.card(UPGRADE + sid))
            slots.level_up(sid)
    return cards


def test_every_card_fits_in_its_frame(lang: str, fonts: Fonts) -> None:
    width = card_width()
    for card in all_cards():
        lines = card_layout(fonts.small, card)
        where = f"[{lang}] {card}"
        assert fits(fonts.mid, lines.title, width), f"título ancho: {where}"
        assert len(lines.description) <= ui_config.UPGRADE_CARD_DESC_LINES, f"3 líneas: {where}"
        assert all(fits(fonts.small, line, width) for line in lines.description), where
        assert fits(fonts.small, lines.level, width), f"nivel ancho: {where}"


def test_card_content_fits_in_the_card_height(fonts: Fonts) -> None:
    gap, desc_gap = ui_config.UPGRADE_CARD_LINE_GAP, ui_config.UPGRADE_CARD_DESC_GAP
    small, mid = fonts.small.get_height(), fonts.mid.get_height()
    desc = ui_config.UPGRADE_CARD_DESC_LINES * (small + desc_gap)
    content = ui_config.UPGRADE_CARD_TOP + small + gap + mid + gap + desc + gap + small
    assert content + ui_config.UPGRADE_CARD_TOP <= ui_config.UPGRADE_CARD_H


def test_three_cards_and_the_hint_fit_on_screen(fonts: Fonts) -> None:
    from game.ui.layout import upgrade_card_rects

    rects = upgrade_card_rects(*SCREEN, 3)
    assert rects[0].left >= SCREEN_MARGIN and rects[-1].right <= SCREEN[0] - SCREEN_MARGIN
    hint_bottom = SCREEN[1] // 2 - 95 + fonts.small.get_height() // 2  # offer.py: centrado ahí
    assert hint_bottom < rects[0].top


def test_shop_rows_fit(lang: str, fonts: Fonts) -> None:
    width = ui_config.SHOP_ROW_W - 2 * ui_config.SHOP_ROW_PADDING
    state = GameState(seed=0)
    state.profile.coins = 10**9
    for item_id in SHOP_DEFS:
        state.profile.shop_levels[item_id] = 99
        top, bottom = shop_row_lines(state, item_id)
        assert fits(fonts.small, f"[9] {top}", width), f"[{lang}] {top}"
        assert fits(fonts.small, bottom, width), f"[{lang}] {bottom}"


def test_menu_buttons_fit_with_some_font(lang: str, fonts: Fonts) -> None:
    save = SaveData(checkpoint=Checkpoint(990), progress=RunProgress(player_level=999))
    state = GameState(seed=0, store=SaveStore(MemoryStorage(dump(save))))
    for menu, rects in (
        (MAIN_MENU, main_menu_rects(*SCREEN, 1)),
        (STORY_MENU, main_menu_rects(*SCREEN, 1)),
        (OPTIONS_MENU, main_menu_rects(*SCREEN, 1)),
        (PAUSE_MENU, menu_button_rects(*SCREEN, 1)),
        (CONFIRM_MENU, menu_button_rects(*SCREEN, 1)),
    ):
        room = rects[0].width - BUTTON_PADDING
        for label in menu.labels(state).values():
            assert fits(fonts.mid, label, room) or fits(fonts.small, label, room), (
                f"[{lang}] {label}"
            )


def test_book_pages_fit_on_screen(lang: str, fonts: Fonts) -> None:
    story = StoryRenderer(fonts.small, fonts.mid)
    screen = pygame.Surface(SCREEN)
    inner = PAGE_WIDTH - 2 * PAGE_PADDING
    keys = {page_text_key(n) for n in range(1, STORY.final_level + 1)}
    heart = i18n.t("book.heart", halves=len(STORY.heart_levels), total=len(STORY.heart_levels))
    for key in sorted(keys):
        text = i18n.t(key)
        assert all(fits(fonts.small, ln, inner) for ln in wrap_text(fonts.small, text, inner))
        assert fits(fonts.small, heart, inner), f"[{lang}] {heart}"
        for heading in (None, heart):
            panel = story.draw_page(screen, "T", key, "ayuda", heading)
            head_top = panel.top - 16 - fonts.mid.get_height()
            foot = panel.bottom + 50 + fonts.small.get_height()  # el "Página N" del libro
            assert head_top >= 0 and foot <= SCREEN[1], f"[{lang}] {key}: no entra en pantalla"


def test_welcome_screen_fits(lang: str, fonts: Fonts) -> None:
    slots = SkillSlots()
    for sid in SKILL_DEFS:
        slots.learn(sid, level=MAX_SKILL_LEVEL)
    center = SCREEN[0] // 2
    wide = SCREEN[0] - 2 * SCREEN_MARGIN
    for bosses in (0, 1, 99):
        view = welcome_view(bosses, slots)
        assert fits(fonts.mid, view.title, wide)
        for text in (view.bosses, view.keys, i18n.t("welcome.hint")):
            assert fits(fonts.small, text, wide), f"[{lang}] {text}"
        for s in view.skills:
            row = f"[{s.key}]  {s.name} · {s.level}"
            room = SCREEN[0] - (center - 220 + ui_config.SKILL_ICON + 16) - SCREEN_MARGIN
            assert fits(fonts.small, row, room), f"[{lang}] {row}"
    assert WELCOME_ROW_H * len(SKILL_DEFS) < SCREEN[1]


# --- Helper ------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("text", "lines"),
    [
        ("", [""]),
        ("uno dos tres cuatro cinco", ["uno dos tres", "cuatro", "cinco"]),
        ("hola\nchau", ["hola", "chau"]),
        ("a palabrísimamenteLarga b", ["a", "palabrísimamenteLarga", "b"]),
    ],
)
def test_wrap_text_breaks_by_words(text: str, lines: list[str], fonts: Fonts) -> None:
    width = fonts.small.size("uno dos tres")[0]
    assert wrap_text(fonts.small, text, width) == lines


def test_wrap_text_with_a_word_wider_than_the_width_does_not_loop(fonts: Fonts) -> None:
    assert wrap_text(fonts.small, "abcdefghij klm", 1) == ["abcdefghij", "klm"]


# --- Cache de las tarjetas ---------------------------------------------------------


def test_cards_are_rendered_once_per_offer_and_language(fonts: Fonts) -> None:
    renderer = OfferCardRenderer(fonts.small, fonts.mid)
    offer = [card_text(uid, {}) for uid in list(UPGRADE_DEFS)[:3]]
    first = renderer.surfaces(offer)
    assert renderer.surfaces(list(offer)) is first  # misma oferta: no se vuelve a armar
    assert renderer.surfaces(offer[:2]) is not first  # otra oferta
    again = renderer.surfaces(offer)
    i18n.set_language("en")
    assert renderer.surfaces([card_text(uid, {}) for uid in list(UPGRADE_DEFS)[:3]]) is not again
