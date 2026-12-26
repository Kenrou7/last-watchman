"""Recompensas de historia de los jefes (carta 44): páginas del libro de guardia,
grandes faroles, bendiciones, mitades del corazón, final y modo infinito."""

import json
import random
from dataclasses import replace

import pygame
import pytest

from game import i18n
from game.core.save import SaveData, SaveStore, dump, parse
from game.core.state import GameState
from game.core.storage import MemoryStorage
from game.core.validation import DefinitionError
from game.entities.player import Player
from game.i18n import t
from game.progression.blessing_defs import BLESSING_DEFS, BlessingDef
from game.progression.blessings import Blessings, validate_blessings
from game.progression.upgrades import Modifiers
from game.render.menus import menu_status
from game.story.chronicle import (
    Chronicle,
    heart_halves,
    lanterns_lit,
    page_text_key,
    rewards_for,
)
from game.story.story_defs import STORY
from game.ui.controls import handle_event
from game.ui.menu import MenuOption, Screen
from game.ui.menu_items import STORY_MENU
from game.world.game_level import GameLevel

DT = 1 / 60


def key(k: int) -> pygame.event.Event:
    return pygame.event.Event(pygame.KEYDOWN, key=k)


def click() -> pygame.event.Event:
    return pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=(5, 5))


def state(storage: MemoryStorage | None = None) -> GameState:
    return GameState(seed=0, store=SaveStore(storage if storage is not None else MemoryStorage()))


def kill_boss(s: GameState, level: int) -> None:
    s.game_level = GameLevel(level)
    s.enemies = []
    s.start_boss_fight()
    assert s.boss is not None
    s.boss.hp = 0
    s._update_combat(0)
    s.enemies = []
    assert s.game_level.level == level + 1


def past_animation(s: GameState) -> None:
    """Juega hasta que termina la animación de victoria (el juego sigue mientras dura)."""
    for _ in range(round(STORY.lantern_time / DT) + 2):
        s.update(DT)
        s.enemies = []
        if not s.in_play:
            return


# --- Qué da cada jefe ------------------------------------------------------------


def test_every_boss_gives_a_page_only():
    r = rewards_for(10)
    assert r.page and not (r.lantern or r.blessing or r.heart_half or r.finale)


def test_every_50_also_lights_a_great_lantern():
    r = rewards_for(50)
    assert r.page and r.lantern and not (r.blessing or r.heart_half or r.finale)


def test_every_100_also_gives_a_blessing():
    r = rewards_for(100)
    assert r.page and r.lantern and r.blessing and not (r.heart_half or r.finale)


def test_divinity_500_also_gives_half_of_the_heart():
    r = rewards_for(500)
    assert r.page and r.lantern and r.blessing and r.heart_half and not r.finale


def test_divinity_1000_also_ends_the_story():
    r = rewards_for(1000)
    assert r.page and r.lantern and r.blessing and r.heart_half and r.finale


def test_after_the_end_only_blessings_remain():
    assert rewards_for(1010) == rewards_for(1010).__class__(1010, False, False, False, False, False)
    r = rewards_for(1100)
    assert r.blessing and not (r.page or r.lantern or r.heart_half or r.finale)


def test_first_ten_pages_are_written_and_the_rest_blank():
    assert [page_text_key(n) for n in (10, 100)] == ["book.page.10", "book.page.100"]
    assert page_text_key(110) == page_text_key(500) == STORY.blank_page


@pytest.mark.parametrize("code", ["es", "en"])
def test_the_ten_pages_exist_in_both_languages(code):
    for level in range(10, 101, 10):
        assert i18n.LANGUAGES[code][f"book.page.{level}"].strip()


def test_lanterns_and_heart_halves_count_up_to_the_end():
    assert [lanterns_lit(n) for n in (0, 40, 50, 120, 1000, 5000)] == [0, 0, 1, 2, 20, 20]
    assert [heart_halves(n) for n in (490, 500, 990, 1000)] == [0, 1, 1, 2]
    assert STORY.lantern_count == 20


@pytest.mark.parametrize(
    "change",
    [
        {"lantern_every": 55},  # no es múltiplo de BOSS_EVERY
        {"heart_levels": (1000, 500)},
        {"heart_levels": ()},
        {"written_pages": (10, 1010)},  # pasado el final
        {"written_pages": (110,)},  # sin texto
        {"blank_page": "book.nope"},
        {"victory_time": 0},
    ],
)
def test_story_definition_is_validated(change):
    with pytest.raises(DefinitionError):
        replace(STORY, **change)


# --- Cola de la crónica: animación, páginas y final --------------------------------


def test_chronicle_animates_then_queues_the_page():
    c = Chronicle()
    c.on_boss(rewards_for(10))
    assert c.animating and not c.lantern and c.progress == 0
    c.tick(STORY.victory_time)
    assert not c.animating
    c.next_page()
    assert c.reading and c.page_key == "book.page.10" and c.page_halves == 0
    c.close_page()
    assert not c.reading


def test_chronicle_lantern_animation_is_longer_and_counts():
    c = Chronicle()
    c.on_boss(rewards_for(150))
    assert c.lantern == 3 and c.animation == STORY.lantern_time


def test_finale_waits_for_the_last_page():
    c = Chronicle()
    c.on_boss(rewards_for(1000))
    assert not c.take_finale()  # falta la página
    c.next_page()
    assert c.page_halves == 2
    assert not c.take_finale()
    c.close_page()
    assert c.take_finale() and not c.take_finale()  # una sola vez


def test_chronicle_progress_is_complete_without_animation_and_halfway_mid_animation():
    c = Chronicle()
    assert c.progress == 1.0
    c.on_boss(rewards_for(10))
    c.tick(STORY.victory_time / 2)
    assert c.progress == pytest.approx(0.5)


def test_chronicle_page_key_needs_a_page_on_screen():
    c = Chronicle()
    c.next_page()  # sin páginas: no hace nada
    assert not c.reading
    with pytest.raises(RuntimeError):
        _ = c.page_key


def test_chronicle_pages_are_read_in_order_one_at_a_time():
    c = Chronicle()
    c.on_boss(rewards_for(10))
    c.on_boss(rewards_for(20))
    c.next_page()
    c.next_page()  # con una abierta no pasa a la siguiente
    assert c.page == 10
    c.close_page()
    c.next_page()
    assert c.page == 20


# --- Bendiciones -----------------------------------------------------------------


def test_blessings_are_validated():
    with pytest.raises(DefinitionError):
        validate_blessings({**BLESSING_DEFS, "nope": BlessingDef("no_effect", 0.1)})
    with pytest.raises(DefinitionError):
        validate_blessings({"steady_flame": BLESSING_DEFS["steady_flame"]})  # menos de 3
    with pytest.raises(DefinitionError):
        BlessingDef("damage_mult", 0)


def test_steady_flame_reduces_damage_taken():
    p, mods = Player(0, 0, 100, 10), Modifiers()
    b = Blessings(random.Random(0))
    b.grant("steady_flame", p, mods)
    p.take_damage(100, "contact")
    assert p.hp == 100 - 85


def test_blessing_offer_choose_and_card():
    p, mods = Player(0, 0, 100, 10), Modifiers()
    b = Blessings(random.Random(0))
    b.queue()
    b.next_offer()
    assert b.choosing and len(b.offer or []) == 3
    b.offer = ["noon_glow", "steady_flame", "night_round"]
    assert b.card("noon_glow").description == t("blessing.noon_glow.desc", percent=20, value=0.2)
    b.choose(0, p, mods)
    assert not b.choosing and b.pending == 0 and b.owned == ["noon_glow"]
    assert mods.damage_mult == pytest.approx(1.2)
    assert t("blessing.card_owned", count=1) == b.card("noon_glow").level


def test_blessing_selection_wraps_and_is_ignored_without_offer():
    b = Blessings(random.Random(0))
    b.move_selection(1)  # sin oferta: no hace nada
    assert b.selected == 0
    b.queue()
    b.next_offer()
    b.move_selection(-1)
    assert b.selected == 2
    b.move_selection(1)
    assert b.selected == 0
    b.select(1)
    assert b.selected == 1


def test_choosing_a_blessing_without_offer_fails():
    with pytest.raises(RuntimeError):
        Blessings(random.Random(0)).choose(0, Player(0, 0, 100, 10), Modifiers())


def test_choosing_an_out_of_range_blessing_keeps_the_offer():
    p, mods = Player(0, 0, 100, 10), Modifiers()
    b = Blessings(random.Random(0))
    b.queue()
    b.next_offer()
    b.choose(3, p, mods)
    b.choose(-1, p, mods)
    assert b.choosing and b.pending == 1 and b.owned == []


def test_two_pending_blessings_are_offered_one_after_the_other():
    p, mods = Player(0, 0, 100, 10), Modifiers()
    b = Blessings(random.Random(0))
    b.queue()
    b.queue()
    b.next_offer()
    b.choose(0, p, mods)
    assert b.choosing and b.pending == 1  # la segunda se ofrece sola
    b.choose(0, p, mods)
    assert not b.choosing and b.pending == 0 and len(b.owned) == 2


# --- En la partida ---------------------------------------------------------------


def test_boss_10_shows_victory_then_page_and_leaves_the_reward_pending():
    storage = MemoryStorage()
    s = state(storage)
    kill_boss(s, 10)
    assert s.chronicle.animating and s.in_play  # la animación no pausa
    past_animation(s)
    assert s.skill_reward.pending == 1 and not s.choosing  # se elige desde la pausa (#47)
    assert s.reading and not s.in_play and s.chronicle.page == 10
    handle_event(s, key(pygame.K_LEFT))  # moverse no cierra la página
    assert s.reading
    handle_event(s, key(pygame.K_RETURN))
    assert not s.reading and s.in_play
    assert SaveStore(storage).load().book == (10,)


def test_page_is_kept_in_the_book_even_if_never_read():
    storage = MemoryStorage()
    s = state(storage)
    kill_boss(s, 20)
    s.abandon_run()
    assert SaveStore(storage).load().book == (20,)


def test_boss_50_lights_a_lantern_shown_in_menu_and_pause():
    s = state()
    kill_boss(s, 50)
    assert s.chronicle.lantern == 1 and s.lanterns == 1


def test_boss_100_leaves_a_blessing_pending_in_the_pause_and_keeps_it_on_continue():
    storage = MemoryStorage()
    s = state(storage)
    kill_boss(s, 100)
    past_animation(s)
    s.close_page()
    assert s.blessings.pending == 1 and s.pending_count == 2  # + recompensa de habilidad
    s.toggle_pause()
    s.open_pending()
    s.choose(0)  # recompensa de habilidad
    assert s.blessings.choosing and s.active_offer is s.blessings
    s.blessings.offer = ["steady_flame", "noon_glow", "night_round"]
    s.choose(0)
    assert s.player.damage_taken == pytest.approx(0.85)
    s.abandon_run()
    s.continue_run()
    assert s.blessings.owned == ["steady_flame"]
    assert s.player.damage_taken == pytest.approx(0.85)


def test_boss_1000_shows_the_finale_and_the_game_goes_on():
    storage = MemoryStorage()
    s = state(storage)
    kill_boss(s, 1000)
    assert SaveStore(storage).load().completed
    past_animation(s)
    assert s.chronicle.page_halves == 2
    s.close_page()
    s.update(DT)
    assert s.screen is Screen.FINALE
    s.finale.tick(s.finale.spec.lock)  # pasado el bloqueo inicial, S saltea (carta 63)
    handle_event(s, pygame.event.Event(pygame.KEYDOWN, key=pygame.K_s))
    assert s.screen is Screen.PLAYING and s.game_level.level == 1001
    kill_boss(s, 1010)  # modo infinito: los jefes siguen, sin páginas
    assert not s.chronicle.pages
    assert SaveStore(storage).load().book == (1000,)


def test_finale_ends_by_itself():
    s = state()
    s.chronicle.finale_pending = True
    s._next_finale()
    for _ in range(round(s.finale.spec.duration / DT) + 2):
        s.update(DT)
    assert s.screen is Screen.PLAYING


def test_record_level_is_saved_and_shown_in_menu():
    storage = MemoryStorage()
    s = state(storage)
    kill_boss(s, 30)
    s.abandon_run()
    assert SaveStore(storage).load().best_level == 31
    assert menu_status(s).endswith(t("menu.record", level=31))
    assert menu_status(state()) == t("menu.coins", coins="0")


# --- Libro de guardia en el menú -----------------------------------------------------


def test_book_menu_appears_with_pages_and_turns_them():
    s = state()
    s.show_menu()
    assert MenuOption.BOOK not in STORY_MENU.options(s)
    s.profile.book = (10, 20, 30)
    s.show_menu()
    assert MenuOption.BOOK in STORY_MENU.options(s)
    s.open_book()
    assert s.screen is Screen.BOOK and s.book.current == 10
    handle_event(s, key(pygame.K_RIGHT))
    handle_event(s, click())
    assert s.book.current == 30
    handle_event(s, key(pygame.K_LEFT))
    assert s.book.current == 20
    handle_event(s, key(pygame.K_ESCAPE))
    assert s.screen is Screen.MENU


def test_book_click_on_the_last_page_goes_back_to_menu():
    """En el celular no hay Esc: el toque en la última página vuelve al menú."""
    s = state()
    s.profile.book = (10, 20)
    s.open_book()
    handle_event(s, click())
    assert s.screen is Screen.BOOK and s.book.current == 20
    handle_event(s, key(pygame.K_RIGHT))  # con flechas sigue hojeando en ronda
    handle_event(s, key(pygame.K_RIGHT))
    assert s.book.current == 20
    handle_event(s, click())
    assert s.screen is Screen.MENU


def test_page_closes_with_a_tap_instead_of_starting_the_stick():
    s = state()
    kill_boss(s, 10)
    past_animation(s)
    assert s.reading
    tap = pygame.event.Event(pygame.FINGERDOWN, finger_id=0, x=0.5, y=0.5, dx=0, dy=0, touch_id=0)
    handle_event(s, tap)
    assert not s.reading and s.touch.stick is None


def test_book_does_not_open_empty():
    s = state()
    s.show_menu()
    s.open_book()
    assert s.screen is Screen.MENU


# --- Guardado --------------------------------------------------------------------


def test_story_roundtrip():
    data = SaveData(book=(10, 20), best_level=57, completed=True)
    assert parse(dump(data)) == data


def test_v6_save_migrates_pages_blessings_and_record():
    raw = json.loads(dump(SaveData()))
    for k in ("book", "best_level", "completed"):
        del raw[k]
    raw["version"] = 6
    raw["checkpoint"] = {"boss_level": 120}
    raw["progress"] = {
        "player_level": 3,
        "xp": 0,
        "upgrades": {},
        "weapons": ["magic_bolt"],
        "pending_choices": 0,
        "skills": {"coil": 1},
        "skill_rewards": 0,
        "skill_level_ups": 0,
        "welcome_bosses": None,
    }
    data = parse(json.dumps(raw))
    assert data.book == tuple(range(10, 121, 10))
    assert data.best_level == 121 and not data.completed
    assert data.progress is not None and data.progress.blessing_choices == 1


def test_corrupt_book_and_record_are_discarded():
    raw = json.loads(dump(SaveData(coins=5)))
    raw["book"] = [10, "x"]
    raw["best_level"] = -3
    data = parse(json.dumps(raw))
    assert data.book == () and data.best_level == 1 and data.coins == 5


def test_unknown_blessing_discards_the_progress_only():
    raw = json.loads(dump(SaveData(coins=5)))
    raw["progress"] = {"blessings": ["nope"]}
    data = parse(json.dumps(raw))
    assert data.progress is None and data.coins == 5


# --- Dibujado --------------------------------------------------------------------


def test_story_screens_render():
    from game.render.frame import Renderer  # noqa: PLC0415 - necesita pygame iniciado

    pygame.init()
    try:
        screen = pygame.display.set_mode((1280, 720))
        r = Renderer()
        # Opaco: al blitearlo tapa lo que había (el final viene después de la partida)
        assert not r.dawn_backdrop.get_flags() & pygame.SRCALPHA
        s = state()
        kill_boss(s, 50)
        r.draw(screen, s)  # animación del gran farol
        s.chronicle.animation = 0
        s.chronicle.next_page()
        r.draw(screen, s)  # página
        s.chronicle.close_page()
        s.blessings.queue()
        s.blessings.next_offer()
        s.picking = True  # elegida desde la pausa
        r.draw(screen, s)  # bendición
        s.profile.completed = True
        s.profile.book = (10, 500)
        s.show_menu()
        r.draw(screen, s)
        s.open_book()
        handle_event(s, key(pygame.K_RIGHT))
        r.draw(screen, s)  # página manchada de niebla
        s.chronicle.finale_pending = True
        s.screen = Screen.PLAYING
        s._next_finale()
        r.draw(screen, s)
    finally:
        pygame.quit()
