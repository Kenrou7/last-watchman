"""Paneles de datos del modo debug (D, C, L): teclas, contenido y que no pausan."""

import pygame
import pytest

from game.core import config
from game.core.debug import DebugState, Panel
from game.core.debug_panels import level_data, nearest_enemies, own_stats, panel_content
from game.core.save import SaveStore
from game.core.state import GameState
from game.core.storage import MemoryStorage
from game.entities import entity_config
from game.entities.affix_defs import AFFIX_DEFS
from game.entities.elites import make_elite
from game.progression.upgrades import Modifiers, apply_upgrade, pickup_radius
from game.progression.xp import Gem
from game.render.debug import help_lines
from game.ui.controls import handle_event
from game.ui.input import PANEL_KEYS
from game.world.spawner import build_enemy
from game.world.wave_defs import BOSS_EVERY
from game.world.waves import EnemyScaling

KEY_OF = {panel: k for k, panel in PANEL_KEYS.items()}


def key(k: int) -> pygame.event.Event:
    return pygame.event.Event(pygame.KEYDOWN, key=k, mod=0)


def debug_state(level: int = 1) -> GameState:
    s = GameState(seed=0, store=SaveStore(MemoryStorage()), debug=DebugState(allowed=True))
    s.restart(level)
    handle_event(s, key(pygame.K_F1))
    assert s.debug.active
    return s


def press(s: GameState, panel: Panel) -> None:
    handle_event(s, key(KEY_OF[panel]))


def place(s: GameState, dx: float, kind: str = "basic"):
    e = build_enemy(kind, s.player.x + dx, s.player.y, EnemyScaling())
    s.enemies.append(e)
    return e


# --- Teclas ------------------------------------------------------------------


def test_panel_keys_toggle_independently_and_stack():
    s = debug_state()
    press(s, Panel.SELF)
    press(s, Panel.LEVEL)
    assert s.debug.panels == {Panel.SELF, Panel.LEVEL}
    press(s, Panel.ENEMIES)
    assert s.debug.panels == set(Panel)
    press(s, Panel.SELF)
    assert s.debug.panels == {Panel.ENEMIES, Panel.LEVEL}


def test_toggling_panels_does_not_pause():
    s = debug_state()
    for panel in Panel:
        press(s, panel)
    assert not s.paused
    assert s.in_play


def test_panel_keys_ignored_with_debug_off():
    s = GameState(seed=0, store=SaveStore(MemoryStorage()), debug=DebugState(allowed=True))
    s.restart(1)
    press(s, Panel.SELF)
    assert not s.debug.panels


def test_panel_keys_ignored_when_not_in_play():
    s = debug_state()
    s.toggle_pause()
    press(s, Panel.SELF)
    assert not s.debug.panels


def test_help_lists_panel_keys():
    lines = help_lines()
    for k, panel in PANEL_KEYS.items():
        assert f"{pygame.key.name(k).upper()}: {panel.value}" in lines


# --- Stats propias -----------------------------------------------------------


def test_pickup_radius_uses_base_and_multiplier():
    assert pickup_radius(Modifiers()) == entity_config.PICKUP_RADIUS
    assert pickup_radius(Modifiers(pickup_mult=1.5)) == entity_config.PICKUP_RADIUS * 1.5


def test_own_stats_show_effective_values():
    s = debug_state()
    before = own_stats(s).lines
    assert f"radio de recogida {pickup_radius(s.upgrades.mods):.0f}" in before[2]
    apply_upgrade("damage", s.player, s.upgrades.mods, s.upgrades.levels)
    after = own_stats(s).lines
    assert after != before
    assert f"daño x{s.upgrades.mods.damage_mult:.2f}" in after[3]
    assert any("1" in line and line.startswith("mejoras") for line in after)
    w = s.weapons[0]
    assert any(
        w.stats.name in line and f"{w.stats.damage * s.upgrades.mods.damage_mult:.1f}" in line
        for line in after
    )


def test_own_stats_show_max_hp_and_shop_levels():
    s = debug_state()
    apply_upgrade("max_hp", s.player, s.upgrades.mods, s.upgrades.levels)
    assert f"vida {s.player.hp}/{s.player.max_hp}" in own_stats(s).lines[0]
    s.profile.shop_levels["damage"] = 2
    shop_line = next(line for line in own_stats(s).lines if line.startswith("tienda"))
    assert shop_line.endswith("2")


# --- Enemigos cercanos -------------------------------------------------------


def test_nearest_enemies_lists_only_the_closest_in_order():
    s = debug_state()
    s.enemies.clear()
    for dx in (700, 100, 600, 200, 500, 300, 400):
        place(s, dx)
    content = nearest_enemies(s)
    assert len(content.lines) == 1 + config.DEBUG_NEAREST_ENEMIES
    # Sin afijos y con la misma vida: el orden se ve con la cuenta de enemigos distintos
    s.enemies[1].hp = 1  # el de dx=100
    s.enemies[3].hp = 2  # dx=200
    lines = nearest_enemies(s).lines[1:]
    assert " 1/" in lines[0]
    assert " 2/" in lines[1]


def test_nearest_enemies_shows_affix_name_and_level_scaling():
    s = debug_state(level=5)
    s.enemies.clear()
    e = place(s, 50)
    affix = next(iter(AFFIX_DEFS))
    make_elite(e, (affix,), float("inf"))
    lines = nearest_enemies(s).lines
    assert AFFIX_DEFS[affix].name in lines[1]
    sc = s.game_level.scaling
    assert f"vida x{sc.hp_mult:.2f}" in lines[0]
    assert f"daño x{sc.damage_mult:.2f}" in lines[0]


def test_nearest_enemies_without_enemies():
    s = debug_state()
    s.enemies.clear()
    assert nearest_enemies(s).lines[-1] == "sin enemigos"


# --- Datos del nivel ---------------------------------------------------------


def test_level_data_counts_and_fps():
    s = debug_state()
    s.enemies.clear()
    place(s, 100)
    s.gems = [Gem(0, 0, 1, 5)]
    s.coins = []
    s.game_level.kills = 3
    s.debug.fps = 59.6
    text = "\n".join(level_data(s).lines)
    assert f"bajas 3/{s.game_level.quota}" in text
    assert "enemigos vivos 1" in text
    assert "gemas en el piso 1" in text
    assert "monedas en el piso 0" in text
    assert "FPS 60" in text


def test_level_data_on_boss_level_has_no_quota():
    s = debug_state(level=BOSS_EVERY)
    text = "\n".join(level_data(s).lines)
    assert "nivel de jefe" in text
    assert "bajas" not in text


@pytest.mark.parametrize("panel", list(Panel))
def test_panel_content_dispatches_every_panel(panel):
    s = debug_state()
    assert panel_content(s, panel).title == panel.value
