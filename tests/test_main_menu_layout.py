"""El menú de inicio entra entero en pantalla (carta 55): sereno, título, botones y ayudas.

Se dibuja con las fuentes reales, con y sin partida guardada, en todos los idiomas y
con las ayudas de teclado o de celular.
"""

from collections.abc import Iterator

import pygame
import pytest

from game import i18n
from game.core import config
from game.core.save import SaveData, SaveStore, dump
from game.core.state import GameState
from game.core.storage import MemoryStorage
from game.i18n import LANGUAGES
from game.progression.progress import Checkpoint, RunProgress
from game.render.frame import LANTERNS_TOP, Renderer
from game.render.menus import draw_main_menu

HERO_MIN_AIR = 16  # px libres como mínimo entre la fila de faroles y el sereno

# Sin progreso (5 botones) y con todo (7: Continuar y el libro de guardia)
SAVES = {
    "nuevo": SaveData(intro_seen=True),
    "con progreso": SaveData(
        intro_seen=True,
        checkpoint=Checkpoint(990),
        progress=RunProgress(player_level=999),
        book=(10, 20),
        best_level=999,
    ),
}


@pytest.fixture(scope="module")
def renderer() -> Iterator[tuple[pygame.Surface, Renderer]]:
    pygame.init()
    screen = pygame.display.set_mode((config.SCREEN_WIDTH, config.SCREEN_HEIGHT))
    yield screen, Renderer()
    pygame.quit()


@pytest.mark.parametrize("touch", [False, True], ids=["teclado", "celular"])
@pytest.mark.parametrize("save", SAVES.values(), ids=SAVES.keys())
@pytest.mark.parametrize("lang", sorted(LANGUAGES))
def test_main_menu_fits_on_screen(
    renderer: tuple[pygame.Surface, Renderer], lang: str, save: SaveData, touch: bool
) -> None:
    i18n.set_language(lang)  # conftest restaura el español
    screen, r = renderer
    state = GameState(seed=0, store=SaveStore(MemoryStorage(dump(save))))
    state.show_menu()
    state.touch.active = touch

    drawn = draw_main_menu(screen, state, r.fonts, r.hero, r.menu_text)
    lanterns = r.story.draw_lanterns(screen, state.lanterns, LANTERNS_TOP)

    bounds = screen.get_rect()
    for rect in drawn.all():
        assert bounds.contains(rect), f"{rect} se sale de la pantalla"
    assert drawn.hero.top >= lanterns.bottom + HERO_MIN_AIR, "el sereno pisa los faroles"
    # De arriba abajo, sin pisarse
    stack = [drawn.hero, drawn.title, drawn.subtitle, drawn.coins, drawn.buttons, *drawn.hints]
    for upper, lower in zip(stack, stack[1:], strict=False):
        assert upper.bottom <= lower.top, f"{upper} pisa a {lower}"


def test_main_menu_with_progress_shows_seven_buttons() -> None:
    """El caso más alto del test de arriba: están todas las opciones."""
    state = GameState(seed=0, store=SaveStore(MemoryStorage(dump(SAVES["con progreso"]))))
    state.show_menu()
    assert len(state.main_menu.items) == 7
