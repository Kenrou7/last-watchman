"""Peligros del jefe en pantalla: qué sprites y dónde, sin pantalla."""

import math

import pytest

from game.bosses.patterns import Hazard
from game.render.boss import MIN_DOT_STEP, hazard_sprites
from game.render.sprites import SpriteBank


@pytest.fixture(scope="module")
def bank() -> SpriteBank:
    return SpriteBank()


def test_circle_hazard_is_one_area_sprite_relative_to_the_camera(bank: SpriteBank):
    h = Hazard("slam", 150, 220, radius=40)
    [(sprite, x, y, flip)] = hazard_sprites([h], bank, 100, 200)
    assert sprite is bank.hazard(40, True, True)
    assert (x, y, flip) == (50, 20, False)


def test_active_hazard_uses_the_non_warning_sprite(bank: SpriteBank):
    h = Hazard("slam", 0, 0, radius=40, warning=False)
    [(sprite, *_)] = hazard_sprites([h], bank, 0, 0)
    assert sprite is bank.hazard(40, True, False)


def test_line_hazard_is_dotted_along_its_angle(bank: SpriteBank):
    radius = 20.0  # paso = 20 * 0.9 = 18 px (más que el mínimo)
    h = Hazard("beam", 10, 10, radius=radius, angle=math.pi / 2, length=90)
    dots = list(hazard_sprites([h], bank, 0, 0))
    assert len(dots) == 6  # 0, 18, … 90
    assert all(s is bank.hazard(radius, False, True) for s, *_ in dots)
    assert [x for _, x, _, _ in dots] == pytest.approx([10] * 6)
    assert [y for _, _, y, _ in dots] == pytest.approx([10 + 18 * i for i in range(6)])


def test_thin_line_uses_the_minimum_step(bank: SpriteBank):
    h = Hazard("beam", 0, 0, radius=2, length=4 * MIN_DOT_STEP)
    dots = list(hazard_sprites([h], bank, 0, 0))
    assert [x for _, x, _, _ in dots] == pytest.approx([i * MIN_DOT_STEP for i in range(5)])


def test_several_hazards_are_all_drawn(bank: SpriteBank):
    hazards = [Hazard("slam", 0, 0, radius=30), Hazard("beam", 0, 0, radius=20, length=17)]
    assert len(list(hazard_sprites(hazards, bank, 0, 0))) == 1 + 1
