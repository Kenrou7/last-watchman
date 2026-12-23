"""Pantalla del permiso de métricas: se dibuja y el texto entra, en todos los idiomas."""

from collections.abc import Iterator

import pygame
import pytest

from game import i18n
from game.core import config
from game.core.state import GameState
from game.i18n import LANGUAGES, t
from game.render.consent import QUESTION_LINE, QUESTION_TOP, question_lines
from game.render.frame import Renderer
from game.telemetry.consent_view import ConsentScreen
from game.ui import ui_config
from game.ui.layout import consent_rects

MAX_QUESTION_LINES = 3
SCREEN_MARGIN = 20  # px mínimos entre un texto y el borde de la pantalla


@pytest.fixture(scope="module")
def renderer() -> Iterator[tuple[pygame.Surface, Renderer]]:
    pygame.init()
    screen = pygame.display.set_mode((config.SCREEN_WIDTH, config.SCREEN_HEIGHT))
    yield screen, Renderer()
    pygame.quit()


@pytest.mark.parametrize("touch", [False, True], ids=["teclado", "celular"])
@pytest.mark.parametrize("lang", sorted(LANGUAGES))
def test_consent_screen_draws_and_its_text_fits(
    renderer: tuple[pygame.Surface, Renderer], lang: str, touch: bool
) -> None:
    i18n.set_language(lang)  # conftest restaura el español
    screen, r = renderer
    state = GameState(seed=0)
    state.touch.active = touch
    state.open_consent()
    assert state.screen is ConsentScreen.ASK
    r.draw(screen, state)

    lines = question_lines(r.fonts.mid)
    assert 1 <= len(lines) <= MAX_QUESTION_LINES
    assert all(r.fonts.mid.size(line)[0] <= ui_config.CONSENT_TEXT_WIDTH for line in lines)
    question_bottom = QUESTION_TOP + len(lines) * QUESTION_LINE
    buttons = consent_rects(config.SCREEN_WIDTH, config.SCREEN_HEIGHT, 2)
    assert question_bottom < buttons[0].top, "la pregunta pisa los botones"
    for rect, key in zip(buttons, ("consent.yes", "consent.no"), strict=True):
        assert r.fonts.mid.size(t(key))[0] <= rect.width - 2 * 10
    note = r.fonts.small.size(t("consent.note"))[0]
    assert note <= config.SCREEN_WIDTH - 2 * SCREEN_MARGIN
