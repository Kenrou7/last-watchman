"""Accesibilidad: contraste de los textos (WCAG AA) y contorno de los textos del HUD."""

import pygame
import pytest

from game.core import config
from game.core.state import GameState
from game.render import outline
from game.render import palette as pal
from game.render.frame import Renderer
from game.render.hud import draw_hud
from game.render.outline import OutlinedTextCache, outlined, outlined_rect
from game.render.shop import shop_row_colors

AA_SMALL = 4.5  # WCAG AA para texto chico


def _linear(channel: int) -> float:
    c = channel / 255
    return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4


def _luminance(color: pal.Color) -> float:
    r, g, b = (_linear(v) for v in color)
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast(a: pal.Color, b: pal.Color) -> float:
    hi, lo = sorted((_luminance(a), _luminance(b)), reverse=True)
    return (hi + 0.05) / (lo + 0.05)


BACKGROUNDS = {"PANEL": pal.PANEL, "GROUND": pal.GROUND, "NIGHT": pal.NIGHT, "PAGE": pal.PAGE}
TEXTS = {
    "TEXT": pal.TEXT,
    "TEXT_DIM": pal.TEXT_DIM,
    "TEXT_LOCKED": pal.TEXT_LOCKED,
    "ACCENT": pal.ACCENT,
    "GOLD": pal.GOLD,
}


@pytest.mark.parametrize("bg", BACKGROUNDS)
@pytest.mark.parametrize("fg", TEXTS)
def test_menu_texts_reach_aa_over_their_backgrounds(fg: str, bg: str) -> None:
    assert contrast(TEXTS[fg], BACKGROUNDS[bg]) >= AA_SMALL, f"{fg} sobre {bg}"


@pytest.mark.parametrize("fg", ["TEXT", "TEXT_DIM", "ACCENT"])
def test_hud_texts_reach_aa_over_their_outline(fg: str) -> None:
    assert contrast(TEXTS[fg], pal.OUTLINE) >= AA_SMALL


def test_dim_text_stays_distinguishable_from_text_and_locked_is_reddish() -> None:
    assert contrast(pal.TEXT, pal.TEXT_DIM) >= 1.5
    r, g, _ = pal.TEXT_LOCKED
    assert r > g + 40
    assert pal.TEXT_LOCKED not in (pal.CURSE, pal.HURT_VIGNETTE, pal.TEXT_DIM)


def test_shop_row_colors_mark_only_the_unaffordable_cost() -> None:
    assert shop_row_colors(True) == (pal.TEXT, pal.TEXT)
    assert shop_row_colors(False) == (pal.TEXT_DIM, pal.TEXT_LOCKED)


@pytest.fixture(scope="module")
def font() -> pygame.font.Font:
    pygame.init()
    return pygame.font.Font(None, config.FONT_SIZE)


def test_outlined_is_bigger_and_has_outline_pixels(font: pygame.font.Font) -> None:
    width = 2
    plain = font.render("Nivel 3", True, pal.TEXT)
    surf = outlined(font, "Nivel 3", pal.TEXT, width)
    assert surf.get_size() == (plain.get_width() + 2 * width, plain.get_height() + 2 * width)
    opaque = {
        tuple(surf.get_at((x, y)))[:3]
        for x in range(surf.get_width())
        for y in range(surf.get_height())
        if surf.get_at((x, y)).a == 255
    }
    assert pal.OUTLINE in opaque and pal.TEXT in opaque
    assert surf.get_at((0, 0)).a == 0  # la esquina queda transparente


def test_outlined_rect_keeps_the_letters_where_the_plain_text_was(
    font: pygame.font.Font,
) -> None:
    surf = outlined(font, "100/100", pal.TEXT, 2)
    plain = font.render("100/100", True, pal.TEXT).get_rect(topright=(500, 14))
    rect = outlined_rect(surf, 2, topright=(500, 14))
    assert rect.inflate(-4, -4) == plain


def test_cache_reuses_the_surface_until_text_or_color_change(
    font: pygame.font.Font, monkeypatch: pytest.MonkeyPatch
) -> None:
    calls: list[str] = []
    real = outline.outlined

    def spy(*args: object, **kwargs: object) -> pygame.Surface:
        calls.append(str(args[1]))
        return real(*args, **kwargs)  # type: ignore[arg-type]

    monkeypatch.setattr(outline, "outlined", spy)
    cache = OutlinedTextCache(font)
    first = cache.get("hp", "10/10", pal.TEXT)
    assert cache.get("hp", "10/10", pal.TEXT) is first
    assert len(calls) == 1
    assert cache.get("hp", "9/10", pal.TEXT) is not first
    assert cache.get("hp", "9/10", pal.ACCENT) is not first
    assert len(calls) == 3
    cache.get("coins", "9/10", pal.TEXT)  # otro slot: su propia entrada
    assert len(calls) == 4


def test_drawing_the_hud_twice_without_changes_renders_once(
    font: pygame.font.Font, monkeypatch: pytest.MonkeyPatch
) -> None:
    calls: list[str] = []
    real = outline.outlined

    def spy(*args: object, **kwargs: object) -> pygame.Surface:
        calls.append(str(args[1]))
        return real(*args, **kwargs)  # type: ignore[arg-type]

    monkeypatch.setattr(outline, "outlined", spy)
    screen = pygame.Surface((config.SCREEN_WIDTH, config.SCREEN_HEIGHT))
    r = Renderer()
    state = GameState(seed=0)
    cache = OutlinedTextCache(font)
    coin = r.sprites.coin(6).image
    draw_hud(screen, state, cache, coin)
    first = len(calls)
    assert first >= 4  # vida, monedas, nivel de juego, nivel de jugador y timer
    draw_hud(screen, state, cache, coin)
    assert len(calls) == first
    state.player.hp -= 10  # cambió el texto de la vida: solo ese se vuelve a armar
    draw_hud(screen, state, cache, coin)
    assert len(calls) == first + 1
