"""Cartel del tutorial: texto, a qué apunta y dónde va (carta 52)."""

import pygame
import pytest

from game import i18n
from game.core import config
from game.core.state import GameState
from game.entities.loot import Coin
from game.progression.xp import Gem
from game.render.frame import Renderer
from game.render.tutorial import hint_text, panel_rect, step_text, target_rect, wrap
from game.tutorial.tutorial_defs import TUTORIAL_STEPS, Target
from game.ui.layout import menu_button_rects
from game.ui.menu import PauseOption
from game.ui.touch import TouchControls, pause_button_rect, tutorial_skip_rect
from game.world.spawner import build_enemy

SIZE = (config.SCREEN_WIDTH, config.SCREEN_HEIGHT)
STEPS = {s.id: s for s in TUTORIAL_STEPS}


@pytest.fixture
def font():
    pygame.init()
    yield pygame.font.Font(None, config.FONT_SIZE)
    pygame.quit()


def world() -> GameState:
    """Una partida con algo de cada cosa cerca del jugador."""
    s = GameState(seed=0, tutorial=True)
    p = s.player
    s.enemies = [build_enemy("basic", p.x + 200, p.y), build_enemy("basic", p.x - 90, p.y)]
    s.gems = [Gem(p.x + 60, p.y + 40, 1, 6)]
    s.coins = [Coin(p.x - 60, p.y + 50, 1, 7)]
    s.experience.add(s.experience.needed)  # "Mejoras (1)"
    return s


def test_open_upgrades_names_the_real_pause_option():
    s = world()
    assert step_text(s, STEPS["open_upgrades"]) == "Entrá en «Mejoras (1)»."
    i18n.set_language("en")
    assert step_text(s, STEPS["open_shop"]) == "Open “Shop”."


def test_hint_tells_how_to_go_on_and_how_to_skip():
    touch = TouchControls()
    assert hint_text(STEPS["you"], touch) == "Enter o Espacio: seguir · S: saltear tutorial"
    assert hint_text(STEPS["level_up"], touch) == "S: saltear tutorial"


def test_on_touch_texts_talk_about_tapping_not_keys():
    s = world()
    s.touch.touched()
    assert hint_text(STEPS["you"], s.touch) == "Tocá para seguir"
    assert hint_text(STEPS["level_up"], s.touch) == "Hacelo para seguir"
    for step in TUTORIAL_STEPS:
        text = step_text(s, step)
        assert "Esc" not in text and "flechas" not in text
    assert "Arrastrá" in step_text(s, STEPS["you"])
    i18n.set_language("en")
    assert step_text(s, STEPS["coin_pause"]) == "Tap the pause button."


def test_touch_skip_button_stays_clear_of_the_card_and_the_controls():
    skip = tutorial_skip_rect(SIZE[1])
    assert pygame.Rect(0, 0, *SIZE).contains(skip)
    assert not skip.colliderect(panel_rect(None, 120, SIZE))
    assert not skip.colliderect(pause_button_rect(SIZE[0]))


def test_targets_point_at_the_nearest_thing_on_screen(font):
    s = world()
    player = target_rect(s, Target.PLAYER, font, SIZE)
    enemy = target_rect(s, Target.ENEMY, font, SIZE)
    assert player is not None and player.center == (SIZE[0] // 2, SIZE[1] // 2)
    assert enemy is not None and enemy.centerx == player.centerx - 90
    s.gems = []
    assert target_rect(s, Target.GEM, font, SIZE) is None


def test_pause_option_target_is_its_button(font):
    s = world()
    buttons = menu_button_rects(*SIZE, len(s.pause_menu.items))
    shop = s.pause_menu.items.index(PauseOption.SHOP)
    assert target_rect(s, Target.SHOP_OPTION, font, SIZE) == buttons[shop]


def test_level_target_sits_top_right(font):
    rect = target_rect(world(), Target.PLAYER_LEVEL, font, SIZE)
    assert rect is not None and rect.right < SIZE[0] and rect.top < 40


def test_panel_moves_out_of_the_way():
    w, h = SIZE
    assert panel_rect(None, 100, SIZE).bottom > h - 50  # abajo por defecto
    low = pygame.Rect(w // 2, h - 100, 40, 40)
    assert panel_rect(low, 100, SIZE).top < h // 2  # lo señalado está abajo: arriba
    button = menu_button_rects(w, h, 5)[1]
    side = panel_rect(button, 100, SIZE)
    assert side.left > button.right and not side.colliderect(button)


def test_wrap_fits_the_width(font):
    text = step_text(world(), STEPS["enemy"])
    lines = wrap(font, text, 300)
    assert len(lines) > 1 and " ".join(lines) == text
    assert all(font.size(line)[0] <= 300 for line in lines)


@pytest.mark.parametrize("step", TUTORIAL_STEPS, ids=lambda s: s.id)
def test_every_card_draws(step):
    pygame.init()
    try:
        screen = pygame.display.set_mode(SIZE)
        s = world()
        s.tutorial.current = step
        s.paused = step.target in (Target.UPGRADES_OPTION, Target.SHOP_OPTION)
        Renderer().draw(screen, s)
        s.touch.touched()
        Renderer().draw(screen, s)  # en el celular: con el botón de saltear
    finally:
        pygame.quit()
