"""Modo debug (F1): dónde existe, controles y cada truco, sin dibujar."""

import time

import pygame
import pytest

from game.core import config
from game.core.debug import Cheat, DebugState, debug_allowed
from game.core.save import SaveStore
from game.core.state import GameState
from game.core.storage import MemoryStorage
from game.entities import entity_config
from game.progression.progress import Checkpoint
from game.render.debug import help_lines
from game.render.hud import hud_texts
from game.render.menus import menu_labels
from game.ui.controls import handle_event
from game.ui.input import CHEAT_KEYS, direction_from_keys
from game.ui.menu import Screen
from game.world.wave_defs import BOSS_EVERY

KEY_OF = {cheat: k for k, cheat in CHEAT_KEYS.items()}


def key(k: int, mod: int = 0) -> pygame.event.Event:
    return pygame.event.Event(pygame.KEYDOWN, key=k, mod=mod)


def debug_state(level: int = 1) -> GameState:
    s = GameState(seed=0, store=SaveStore(MemoryStorage()), debug=DebugState(allowed=True))
    s.restart(level)
    handle_event(s, key(pygame.K_F1))
    assert s.debug.active
    return s


def cheat(s: GameState, c: Cheat) -> None:
    handle_event(s, key(KEY_OF[c]))


class Pressed(dict):
    def __getitem__(self, k: int) -> bool:
        return self.get(k, False)


# --- Dónde existe ------------------------------------------------------------


@pytest.mark.parametrize(
    ("host", "allowed"),
    [
        (None, True),  # desktop
        ("localhost", True),
        ("card-37-debug-mode.last-watchman.pages.dev", True),  # preview
        ("dev.last-watchman.pages.dev", True),
        ("last-watchman.pages.dev", False),  # producción
        ("Last-Watchman.pages.dev", False),
        ("html-classic.itch.zone", False),  # itch.io
    ],
)
def test_debug_allowed_everywhere_but_production_and_itch(host, allowed):
    assert debug_allowed(host) is allowed


def test_f1_does_nothing_in_production():
    s = GameState(seed=0, debug=DebugState(allowed=False))
    handle_event(s, key(pygame.K_F1))
    assert not s.debug.active
    handle_event(s, key(pygame.K_k))  # sin debug, K no es un truco
    s.player.hp = 1
    assert s.player.take_damage(1, "contact")


def test_default_state_cannot_enable_debug():
    s = GameState(seed=0)
    handle_event(s, key(pygame.K_F1))
    assert not s.debug.active


def test_f1_toggles_in_menu_and_while_playing():
    s = debug_state()
    handle_event(s, key(pygame.K_F1))
    assert not s.debug.active
    s.show_menu()
    handle_event(s, key(pygame.K_F1))
    assert s.debug.active
    assert s.screen is Screen.MENU


def test_f2_toggles_key_list_and_status_shows_active_cheats():
    s = debug_state()
    assert s.debug.status() == "DEBUG · F2: teclas"
    handle_event(s, key(pygame.K_F2))
    cheat(s, Cheat.GOD)
    cheat(s, Cheat.SPEED)
    assert s.debug.show_help
    assert s.debug.status() == "DEBUG · invulnerable · x2 · F2: ocultar teclas"


def test_help_lists_every_cheat_key():
    pygame.init()
    lines = help_lines()
    for c in Cheat:
        assert any(line.endswith(c.value) for line in lines)
    assert "I: invulnerable" in lines


# --- Movimiento --------------------------------------------------------------


def test_debug_moves_only_with_arrows():
    wasd = Pressed({pygame.K_d: True, pygame.K_s: True})
    arrows = Pressed({pygame.K_RIGHT: True, pygame.K_UP: True})
    assert direction_from_keys(wasd) == (0, 0)
    assert direction_from_keys(arrows) == (1, -1)


def test_cheat_letters_do_not_pause_or_quit():
    s = debug_state()
    for k in CHEAT_KEYS:
        if CHEAT_KEYS[k] in (Cheat.LEVEL_UP, Cheat.NEXT_LEVEL, Cheat.NEXT_BOSS):
            continue
        handle_event(s, key(k))
    assert s.screen is Screen.PLAYING
    assert not s.paused


# --- Trucos ------------------------------------------------------------------


def test_invulnerable_takes_no_damage_and_turns_off_with_debug():
    s = debug_state()
    cheat(s, Cheat.GOD)
    hp = s.player.hp
    assert not s.player.take_damage(999, "contact")
    s.update(1 / 60)
    assert not s.player.take_damage(999, "contact")
    assert s.player.hp == hp
    handle_event(s, key(pygame.K_F1))  # sin debug, vuelve a recibir daño
    s.update(1 / 60)
    assert s.player.take_damage(1, "contact")


def test_heal_fills_hp():
    s = debug_state()
    s.player.hp = 3
    cheat(s, Cheat.HEAL)
    assert s.player.hp == s.player.max_hp


def test_kill_all_kills_with_normal_loot():
    s = debug_state()
    for _ in range(5):
        s.spawn_enemy()
    assert len(s.enemies) == 5
    cheat(s, Cheat.KILL_ALL)
    assert s.enemies == []
    assert s.kills == 5
    assert s.game_level.kills == 5
    assert s.gems  # botín real de los enemigos


def test_next_level_completes_current_level():
    s = debug_state()
    cheat(s, Cheat.NEXT_LEVEL)
    assert s.game_level.level == 2
    assert s.game_level.kills == 0


def test_next_level_on_boss_level_defeats_boss_and_saves_checkpoint():
    s = debug_state(BOSS_EVERY)
    assert s.boss is None  # al empezar el nivel el jefe todavía no apareció
    cheat(s, Cheat.NEXT_LEVEL)
    assert s.game_level.level == BOSS_EVERY + 1
    assert s.boss is None
    assert s.profile.checkpoint is not None
    assert s.profile.checkpoint.boss_level == BOSS_EVERY


def test_next_level_on_boss_level_with_boss_alive():
    s = debug_state(BOSS_EVERY)
    s.update(1 / 60)
    assert s.boss is not None
    cheat(s, Cheat.NEXT_LEVEL)
    assert s.game_level.level == BOSS_EVERY + 1
    assert s.boss_fight is None


def test_next_boss_reaches_boss_level_with_boss_pending():
    s = debug_state(3)
    cheat(s, Cheat.NEXT_BOSS)
    assert s.game_level.level == BOSS_EVERY
    assert s.boss is None
    s.update(1 / 60)
    assert s.boss is not None  # aparece como en una partida normal


def test_next_boss_from_boss_level_goes_to_the_following_one():
    s = debug_state(BOSS_EVERY)
    cheat(s, Cheat.NEXT_BOSS)
    assert s.game_level.level == 2 * BOSS_EVERY
    assert s.profile.checkpoint == Checkpoint(BOSS_EVERY)


@pytest.mark.parametrize("level", [71, 1001, 5001])
@pytest.mark.parametrize("c", [Cheat.NEXT_LEVEL, Cheat.NEXT_BOSS])
def test_level_cheats_are_instant_at_high_levels_with_max_enemies(level, c):
    """Regresión de la carta 46: completar la cuota no simula cada kill."""
    s = debug_state(level)
    for _ in range(entity_config.MAX_ENEMIES):
        s.spawn_enemy()
    start = time.perf_counter()
    cheat(s, c)
    elapsed = time.perf_counter() - start
    assert elapsed < 0.05
    expected = level + 1 if c is Cheat.NEXT_LEVEL else (level // BOSS_EVERY + 1) * BOSS_EVERY
    assert (s.game_level.level, s.game_level.kills) == (expected, 0)
    if c is Cheat.NEXT_BOSS:
        assert s.boss is None


def test_level_up_queues_a_pending_upgrade():
    s = debug_state()
    cheat(s, Cheat.LEVEL_UP)
    assert s.experience.level == 2
    assert s.upgrades.pending == 1 and not s.choosing


def test_cheats_are_ignored_while_choosing_or_paused():
    s = debug_state()
    cheat(s, Cheat.LEVEL_UP)
    s.toggle_pause()
    cheat(s, Cheat.LEVEL_UP)
    cheat(s, Cheat.NEXT_LEVEL)
    s.open_pending()
    assert s.choosing
    cheat(s, Cheat.LEVEL_UP)
    assert s.experience.level == 2 and s.game_level.level == 1


def test_coins_go_to_saved_total():
    store = SaveStore(MemoryStorage())
    s = GameState(seed=0, store=store, debug=DebugState(allowed=True))
    handle_event(s, key(pygame.K_F1))
    cheat(s, Cheat.COINS)
    assert s.total_coins == config.DEBUG_COINS
    assert store.load().coins == config.DEBUG_COINS


def test_coins_show_in_hud_right_away():
    s = debug_state()
    s.run_coins = 7
    cheat(s, Cheat.COINS)
    total = 7 + config.DEBUG_COINS
    assert hud_texts(s)["coins"] == f"{total} (+{total})"


def test_coins_are_not_deposited_twice_when_the_run_ends():
    store = SaveStore(MemoryStorage())
    s = GameState(seed=0, store=store, debug=DebugState(allowed=True))
    s.restart()
    handle_event(s, key(pygame.K_F1))
    s.run_coins = 7
    cheat(s, Cheat.COINS)
    cheat(s, Cheat.COINS)
    s.abandon_run()
    assert s.total_coins == 7 + 2 * config.DEBUG_COINS
    assert store.load().coins == 7 + 2 * config.DEBUG_COINS


def test_speed_multiplies_dt_and_cycles():
    s = debug_state()
    cheat(s, Cheat.SPEED)
    s.update(0.01)
    assert s.elapsed == pytest.approx(0.02)
    cheat(s, Cheat.SPEED)
    s.update(0.01)
    assert s.elapsed == pytest.approx(0.06)
    cheat(s, Cheat.SPEED)
    assert s.debug.time_scale == 1.0


def test_speed_is_normal_with_debug_off():
    s = debug_state()
    cheat(s, Cheat.SPEED)
    handle_event(s, key(pygame.K_F1))
    s.update(0.01)
    assert s.elapsed == pytest.approx(0.01)


# --- Menú: nivel de inicio ---------------------------------------------------


def menu_state() -> GameState:
    s = debug_state()
    s.show_menu()
    return s


def test_menu_arrows_choose_start_level_and_play_uses_it():
    s = menu_state()
    handle_event(s, key(pygame.K_RIGHT))
    handle_event(s, key(pygame.K_RIGHT, mod=pygame.KMOD_LSHIFT))
    assert s.debug.start_level == 12
    handle_event(s, key(pygame.K_LEFT))
    assert s.debug.start_level == 11
    assert menu_labels(s)[s.main_menu.items[0]].endswith("< nivel 11 >")
    s.play()
    assert s.game_level.level == 11


def test_start_level_is_clamped():
    s = menu_state()
    handle_event(s, key(pygame.K_LEFT))
    assert s.debug.start_level == 1
    for _ in range(20):
        handle_event(s, key(pygame.K_RIGHT, mod=pygame.KMOD_SHIFT))
    assert s.debug.start_level == config.DEBUG_MAX_START_LEVEL


def test_start_level_only_applies_with_debug_on():
    s = menu_state()
    handle_event(s, key(pygame.K_RIGHT))
    handle_event(s, key(pygame.K_F1))
    handle_event(s, key(pygame.K_RIGHT))  # sin debug, las flechas solo navegan
    assert s.debug.start_level == 2
    s.play()
    assert s.game_level.level == 1


def test_new_game_with_progress_uses_start_level():
    s = menu_state()
    s.profile.checkpoint = Checkpoint(10)
    handle_event(s, key(pygame.K_RIGHT, mod=pygame.KMOD_SHIFT))
    s.play()
    assert s.screen is Screen.CONFIRM_NEW
    s.new_game()
    assert s.game_level.level == 11
