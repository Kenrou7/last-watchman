import random

import pygame
import pytest

from game import config
from game.controls import handle_event
from game.enemy import Enemy
from game.player import Player
from game.state import GameState
from game.ui import upgrade_card_rects
from game.upgrade_defs import UPGRADE_DEFS
from game.upgrades import Modifiers, apply_upgrade, available_upgrades, roll_offer
from game.weapons import create_weapon
from game.xp import Gem


def state_choosing(seed=0, levels=1):
    """GameState con `levels` subidas de nivel pendientes y la primera oferta en pantalla."""
    s = GameState(seed=seed)
    for _ in range(levels):
        s.experience.add(s.experience.needed - s.experience.xp)
    s.update(1 / 60)
    assert s.choosing
    return s


# --- Tiradas ----------------------------------------------------------------


def test_offer_never_repeats_and_never_includes_maxed():
    rng = random.Random(1)
    for _ in range(500):
        levels = {uid: rng.randint(0, d.max_level) for uid, d in UPGRADE_DEFS.items()}
        offer = roll_offer(rng, levels, 3)
        assert len(offer) == len(set(offer))
        assert all(levels[uid] < UPGRADE_DEFS[uid].max_level for uid in offer)
        assert len(offer) == min(3, len(available_upgrades(levels)))


def test_all_maxed_offers_nothing_and_does_not_pause():
    s = GameState(seed=0)
    s.upgrades.levels = {uid: d.max_level for uid, d in UPGRADE_DEFS.items()}
    s.experience.add(s.experience.needed)
    s.update(1 / 60)
    assert not s.choosing and s.upgrades.pending == 0


def test_cannot_apply_beyond_max():
    p, mods = Player(0, 0, 300, 16), Modifiers()
    levels = {"damage": UPGRADE_DEFS["damage"].max_level}
    with pytest.raises(ValueError):
        apply_upgrade("damage", p, mods, levels)


# --- Efectos --------------------------------------------------------------------


def apply(uid, times=1):
    p, mods = Player(0, 0, 300, 16, max_hp=100), Modifiers()
    levels: dict[str, int] = {}
    for _ in range(times):
        apply_upgrade(uid, p, mods, levels)
    assert levels[uid] == times
    return p, mods


def test_damage_upgrade_increases_projectile_damage():
    _, mods = apply("damage", 2)
    assert mods.damage_mult == pytest.approx(1.4)
    w = create_weapon("magic_bolt")
    shot = w.update(0, Player(0, 0, 1, 1), [Enemy(100, 0, 0, 14, 10, hp=5)], mods)[0]
    assert shot.damage == pytest.approx(10 * 1.4)


def test_fire_rate_upgrade_shortens_cooldown():
    _, mods = apply("fire_rate")
    w = create_weapon("magic_bolt")
    w.update(0, Player(0, 0, 1, 1), [Enemy(100, 0, 0, 14, 10, hp=5)], mods)
    assert w.cooldown_left == pytest.approx(0.8 / 1.15)


def test_move_speed_upgrade():
    p, _ = apply("move_speed", 3)
    assert p.speed == pytest.approx(300 * 1.3)


def test_max_hp_upgrade_raises_max_and_heals():
    p = Player(0, 0, 300, 16, max_hp=100)
    p.hp = 50
    apply_upgrade("max_hp", p, Modifiers(), {})
    assert (p.max_hp, p.hp) == (120, 70)
    p.hp = 115
    apply_upgrade("max_hp", p, Modifiers(), {})
    assert (p.max_hp, p.hp) == (140, 135)


def test_pickup_upgrade_widens_radius_in_state():
    s = GameState(seed=0)
    p = s.player
    gem = Gem(p.x + config.PICKUP_RADIUS + 20, p.y, 1, 6)
    s.gems.append(gem)
    s.update(1 / 60)
    assert gem.x == p.x + config.PICKUP_RADIUS + 20  # fuera del radio base
    apply_upgrade("pickup", p, s.upgrades.mods, s.upgrades.levels)
    s.update(1 / 60)
    assert gem.x < p.x + config.PICKUP_RADIUS + 20  # ahora la atrae


def test_projectile_upgrade_adds_projectiles_in_a_fan():
    _, mods = apply("projectiles", 2)
    w = create_weapon("magic_bolt")
    shots = w.update(0, Player(0, 0, 1, 1), [Enemy(100, 0, 0, 14, 10, hp=5)], mods)
    assert len(shots) == 3
    angles = sorted(round(pygame.math.Vector2(s.vx, s.vy).as_polar()[1], 3) for s in shots)
    assert angles[1] == pytest.approx(0, abs=1e-6)  # el del medio apunta al objetivo
    assert angles[0] < 0 < angles[2]


def test_every_defined_upgrade_has_known_effect():
    from game.upgrades import EFFECTS

    for uid, d in UPGRADE_DEFS.items():
        assert d.effect in EFFECTS, uid
        assert d.max_level >= 1


# --- Pausa y encadenado ---------------------------------------------------------


def test_game_paused_while_choosing():
    s = state_choosing()
    e = Enemy(s.player.x + 300, s.player.y, 100, 14, 10, hp=10**6)
    s.enemies.append(e)
    before = (e.x, e.y, s.elapsed, s.player.x)
    for _ in range(30):
        s.update(1 / 60, (1, 0))
    assert (e.x, e.y, s.elapsed, s.player.x) == before


def test_multiple_level_ups_chain_choices():
    s = state_choosing(levels=3)
    assert s.upgrades.pending == 3
    s.choose(0)
    assert s.choosing and s.upgrades.pending == 2
    s.choose(1)
    s.choose(2)
    assert not s.choosing and s.upgrades.pending == 0
    assert sum(s.upgrades.levels.values()) == 3


# --- Teclado y mouse ------------------------------------------------------------


def key(k):
    return pygame.event.Event(pygame.KEYDOWN, key=k)


def test_choose_with_number_keys():
    s = state_choosing()
    picked = s.upgrades.offer[1]
    handle_event(s, key(pygame.K_2))
    assert s.upgrades.levels == {picked: 1} and not s.choosing


def test_choose_with_arrows_and_enter():
    s = state_choosing()
    handle_event(s, key(pygame.K_RIGHT))
    handle_event(s, key(pygame.K_RIGHT))
    handle_event(s, key(pygame.K_LEFT))
    assert s.upgrades.selected == 1
    handle_event(s, key(pygame.K_LEFT))
    handle_event(s, key(pygame.K_LEFT))  # da la vuelta
    assert s.upgrades.selected == len(s.upgrades.offer) - 1
    picked = s.upgrades.offer[s.upgrades.selected]
    handle_event(s, key(pygame.K_RETURN))
    assert s.upgrades.levels == {picked: 1}


def test_choose_with_mouse():
    s = state_choosing()
    rects = upgrade_card_rects(config.SCREEN_WIDTH, config.SCREEN_HEIGHT, len(s.upgrades.offer))
    handle_event(
        s,
        pygame.event.Event(pygame.MOUSEMOTION, pos=rects[2].center, rel=(0, 0), buttons=(0, 0, 0)),
    )
    assert s.upgrades.selected == 2
    picked = s.upgrades.offer[0]
    handle_event(s, pygame.event.Event(pygame.MOUSEBUTTONDOWN, pos=rects[0].center, button=1))
    assert s.upgrades.levels == {picked: 1}


def test_click_outside_cards_does_nothing():
    s = state_choosing()
    handle_event(s, pygame.event.Event(pygame.MOUSEBUTTONDOWN, pos=(5, 5), button=1))
    assert s.choosing and s.upgrades.levels == {}


def test_cards_do_not_overlap_and_fit_screen():
    rects = upgrade_card_rects(config.SCREEN_WIDTH, config.SCREEN_HEIGHT, 3)
    screen = pygame.Rect(0, 0, config.SCREEN_WIDTH, config.SCREEN_HEIGHT)
    assert all(screen.contains(r) for r in rects)
    assert not rects[0].colliderect(rects[1]) and not rects[1].colliderect(rects[2])


def test_choose_without_offer_is_an_error():
    s = GameState(seed=0)
    assert not s.choosing
    with pytest.raises(RuntimeError):
        s.upgrades.choose(0, s.player)


def test_move_selection_without_offer_does_nothing():
    s = GameState(seed=0)
    s.move_selection(1)
    assert s.upgrades.selected == 0
