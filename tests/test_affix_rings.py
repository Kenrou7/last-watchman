"""Élites reconocibles sin depender del color: cada afijo tiene su forma y su color distinguible."""

import itertools

import numpy as np
import pygame
import pytest

from game.core.validation import DefinitionError
from game.entities.affix_defs import AFFIX_DEFS
from game.render import palette
from game.render.art.affix_rings import AFFIX_MARKS, RING_MARKS, affix_ring, validate_marks
from game.render.sprites import SpriteBank

RADIUS = 20
MIN_DELTA_E = 15.0  # CIE76: por debajo de ~15 dos colores se confunden de un vistazo
AFFIX_IDS = list(AFFIX_DEFS)

# Machado et al. 2009, severidad 1.0, sobre RGB lineal.
MACHADO = {
    "normal": np.eye(3),
    "deuteranopia": np.array(
        [
            [0.367322, 0.860646, -0.227968],
            [0.280085, 0.672501, 0.047413],
            [-0.011820, 0.042940, 0.968881],
        ]
    ),
    "protanopia": np.array(
        [
            [0.152286, 1.052583, -0.204868],
            [0.114503, 0.786281, 0.099216],
            [-0.003882, -0.048116, 1.051998],
        ]
    ),
}
D65 = np.array([0.95047, 1.0, 1.08883])
RGB_TO_XYZ = np.array(
    [
        [0.4124564, 0.3575761, 0.1804375],
        [0.2126729, 0.7151522, 0.0721750],
        [0.0193339, 0.1191920, 0.9503041],
    ]
)


def _to_linear(rgb: tuple[int, int, int]) -> np.ndarray:
    c = np.array(rgb, dtype=float) / 255
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def _to_lab(linear: np.ndarray) -> np.ndarray:
    xyz = (RGB_TO_XYZ @ np.clip(linear, 0, 1)) / D65
    f = np.where(xyz > 216 / 24389, np.cbrt(xyz), (24389 / 27 * xyz + 16) / 116)
    return np.array([116 * f[1] - 16, 500 * (f[0] - f[1]), 200 * (f[1] - f[2])])


def _lab(rgb: tuple[int, int, int], vision: str) -> np.ndarray:
    return _to_lab(MACHADO[vision] @ _to_linear(rgb))


def _luma_gray(rgb: tuple[int, int, int]) -> tuple[int, int, int]:
    y = round(0.2126 * rgb[0] + 0.7152 * rgb[1] + 0.0722 * rgb[2])
    return (y, y, y)


def _alpha(surf: pygame.Surface) -> np.ndarray:
    return pygame.surfarray.array_alpha(surf)


def _gray_pixels(surf: pygame.Surface) -> np.ndarray:
    """Imagen en escala de grises (luminancia) de un sprite, con alfa."""
    rgb = pygame.surfarray.array3d(surf).astype(float)
    gray = rgb @ np.array([0.2126, 0.7152, 0.0722])
    return np.dstack([gray.round(), _alpha(surf)])


@pytest.mark.parametrize("vision", MACHADO)
def test_affix_colors_are_distinguishable(vision: str) -> None:
    for a, b in itertools.combinations(AFFIX_IDS, 2):
        delta = float(
            np.linalg.norm(_lab(AFFIX_DEFS[a].color, vision) - _lab(AFFIX_DEFS[b].color, vision))
        )
        assert delta >= MIN_DELTA_E, f"{a} y {b} se confunden con {vision}: dE={delta:.1f}"


def test_shape_alone_tells_affixes_apart() -> None:
    same = (255, 255, 255)
    masks = {a: _alpha(affix_ring(RADIUS, same, AFFIX_MARKS[a])) for a in AFFIX_IDS}
    for a, b in itertools.combinations(AFFIX_IDS, 2):
        assert masks[a].shape != masks[b].shape or not np.array_equal(masks[a], masks[b]), (a, b)


def test_grayscale_sprites_are_different() -> None:
    images = {
        a: _gray_pixels(affix_ring(RADIUS, _luma_gray(AFFIX_DEFS[a].color), AFFIX_MARKS[a]))
        for a in AFFIX_IDS
    }
    for a, b in itertools.combinations(AFFIX_IDS, 2):
        assert images[a].shape != images[b].shape or not np.array_equal(images[a], images[b]), (
            a,
            b,
        )


def test_every_affix_has_a_known_mark() -> None:
    assert set(AFFIX_MARKS) == set(AFFIX_DEFS)
    assert set(AFFIX_MARKS.values()) <= set(RING_MARKS)


def test_affix_without_mark_fails_validation() -> None:
    marks = dict(AFFIX_MARKS)
    del marks["regen"]
    with pytest.raises(DefinitionError, match="regen"):
        validate_marks(marks, AFFIX_DEFS, RING_MARKS)


def test_unknown_mark_fails_validation() -> None:
    marks = {**AFFIX_MARKS, "regen": "inexistente"}
    with pytest.raises(DefinitionError, match="inexistente"):
        validate_marks(marks, AFFIX_DEFS, RING_MARKS)


def test_ring_is_not_clipped_by_its_canvas() -> None:
    for affix, mark in AFFIX_MARKS.items():
        surf = affix_ring(RADIUS, AFFIX_DEFS[affix].color, mark)
        alpha = _alpha(surf)
        edges = np.concatenate([alpha[0], alpha[-1], alpha[:, 0], alpha[:, -1]])
        assert not edges.any(), f"{mark} toca el borde del lienzo"


def test_bank_caches_affix_rings() -> None:
    bank = SpriteBank()
    assert bank.affix_ring(RADIUS, "explosive") is bank.affix_ring(RADIUS, "explosive")
    assert bank.affix_ring(RADIUS, "explosive") is not bank.affix_ring(RADIUS, "swift")


def test_affix_colors_come_from_the_palette() -> None:
    palette_colors = {v for k, v in vars(palette).items() if k.startswith("AFFIX_")}
    assert {d.color for d in AFFIX_DEFS.values()} <= palette_colors
