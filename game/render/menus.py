"""Dibujado de menú de inicio, pausa y Game over. No modifica el estado."""

import math
from collections.abc import Callable
from dataclasses import dataclass
from enum import Enum

import pygame

from game.core.state import GameState
from game.i18n import t
from game.render import palette as pal
from game.render.hud import format_time
from game.ui.layout import main_menu_rects, menu_button_rects
from game.ui.menu import Selection
from game.ui.menu_items import CONFIRM_MENU, MAIN_MENU, PAUSE_MENU
from game.ui.numbers import compact
from game.ui.touch import hint

BUTTON_PADDING = 20  # px libres a los costados del texto de un botón
CONFIRM_TEXT = ("confirm.erased", "confirm.kept")  # claves de game/i18n


@dataclass(frozen=True)
class Fonts:
    small: pygame.font.Font
    mid: pygame.font.Font
    big: pygame.font.Font


def menu_labels(state: GameState) -> dict[Enum, str]:
    """Texto de cada opción del menú de inicio (registradas en game/ui/menus/)."""
    return MAIN_MENU.labels(state)


def menu_status(state: GameState) -> str:
    """Monedas y, si ya pasó del nivel 1, el récord: "Monedas: 120 · Récord: nivel 37"."""
    coins = t("menu.coins", coins=compact(state.total_coins))
    best = state.profile.best_level
    return coins if best <= 1 else f"{coins} · {t('menu.record', level=best)}"


def pause_labels(state: GameState) -> dict[Enum, str]:
    return PAUSE_MENU.labels(state)


def summary_lines(state: GameState) -> list[str]:
    s = state.summary()
    return [
        t("summary.time", time=format_time(s["time"])),
        t("summary.game_level", level=s["game_level"]),
        t("summary.player_level", level=s["level"]),
        t("summary.kills", kills=s["kills"]),
        t("summary.coins", coins=s["coins"], total=compact(state.total_coins)),
    ]


def _blit_center(screen: pygame.Surface, surf: pygame.Surface, center: tuple[int, int]) -> None:
    screen.blit(surf, surf.get_rect(center=center))


def _text(font: pygame.font.Font, text: str) -> pygame.Surface:
    return font.render(text, True, pal.TEXT)


def draw_panel(
    screen: pygame.Surface, rect: pygame.Rect, selected: bool, bg: pal.Color = pal.PANEL
) -> None:
    """Panel de piedra (botón, carta de mejora, fila de tienda); borde ámbar si está elegido."""
    pygame.draw.rect(screen, bg, rect, border_radius=10)
    edge, width = (pal.ACCENT, 3) if selected else (pal.PANEL_EDGE, 1)
    pygame.draw.rect(screen, edge, rect, width, border_radius=10)


def _draw_buttons(
    screen: pygame.Surface,
    menu: Selection,
    labels: dict,
    fonts: Fonts,
    layout: Callable[[int, int, int], list[pygame.Rect]] = menu_button_rects,
) -> pygame.Rect:
    """Dibuja los botones del menú y devuelve el rectángulo que los contiene.

    Un texto que no entra en el botón ("Continuar (nivel de juego 11 · jugador 34)")
    va con la fuente chica.
    """
    w, h = screen.get_size()
    rects = layout(w, h, len(menu.items))
    for i, (option, rect) in enumerate(zip(menu.items, rects, strict=True)):
        draw_panel(screen, rect, i == menu.selected)
        label = _text(fonts.mid, labels[option])
        if label.get_width() > rect.width - BUTTON_PADDING:
            label = _text(fonts.small, labels[option])
        _blit_center(screen, label, rect.center)
    return rects[0].unionall(rects[1:])


def draw_main_menu(
    screen: pygame.Surface, state: GameState, fonts: Fonts, hero: pygame.Surface
) -> None:
    """Menú de inicio: el sereno, el título, las monedas y los botones."""
    cx = screen.get_width() // 2
    labels = menu_labels(state)
    buttons = _draw_buttons(screen, state.main_menu, labels, fonts, main_menu_rects)
    title = fonts.big.render(t("game.title"), True, pal.ACCENT)
    title_y = buttons.top - 106  # arriba queda lugar para la fila de grandes faroles
    _blit_center(screen, title, (cx, title_y))
    _blit_center(screen, hero, (cx, title_y - title.get_height() // 2 - hero.get_height() // 2))
    subtitle_key = "menu.dawn" if state.profile.completed else "game.subtitle"
    subtitle = fonts.small.render(t(subtitle_key), True, pal.TEXT_DIM)
    _blit_center(screen, subtitle, (cx, title_y + 50))
    coins = fonts.small.render(menu_status(state), True, pal.GOLD)
    _blit_center(screen, coins, (cx, buttons.top - 30))
    _blit_center(
        screen, _text(fonts.small, hint(state.touch, "menu.hint")), (cx, buttons.bottom + 40)
    )
    _blit_center(
        screen, _text(fonts.small, hint(state.touch, "game.controls")), (cx, buttons.bottom + 80)
    )


def draw_pause(screen: pygame.Surface, state: GameState, fonts: Fonts) -> None:
    cx = screen.get_width() // 2
    buttons = _draw_buttons(screen, state.pause_menu, pause_labels(state), fonts)
    _blit_center(
        screen, fonts.big.render(t("pause.title"), True, pal.ACCENT), (cx, buttons.top - 80)
    )
    _blit_center(
        screen, _text(fonts.small, hint(state.touch, "pause.hint")), (cx, buttons.bottom + 40)
    )
    _blit_center(
        screen, _text(fonts.small, hint(state.touch, "game.controls")), (cx, buttons.bottom + 80)
    )


def countdown_text(state: GameState) -> str:
    """ "Reiniciando en 3…": segundos enteros que faltan, sin bajar de 1."""
    return t("game_over.countdown", seconds=max(1, math.ceil(state.restart_timer)))


def draw_game_over(screen: pygame.Surface, state: GameState, fonts: Fonts) -> None:
    """ "Caíste": resumen y cuenta hasta reiniciar solo desde el punto de guardado."""
    cx, cy = screen.get_rect().center
    _blit_center(screen, fonts.big.render(t("game_over.title"), True, pal.ACCENT), (cx, cy - 190))
    _blit_center(screen, _text(fonts.mid, countdown_text(state)), (cx, cy - 130))
    y = cy - 70
    for line in summary_lines(state):
        _blit_center(screen, _text(fonts.mid, line), (cx, y))
        y += 44
    _blit_center(screen, _text(fonts.small, hint(state.touch, "game_over.hint")), (cx, y + 30))


def draw_confirm_new(screen: pygame.Surface, state: GameState, fonts: Fonts) -> None:
    """ "¿Partida nueva?": avisa qué se borra y qué no."""
    cx = screen.get_width() // 2
    buttons = _draw_buttons(screen, state.confirm_menu, CONFIRM_MENU.labels(state), fonts)
    title = fonts.big.render(t("confirm.title"), True, pal.ACCENT)
    _blit_center(screen, title, (cx, buttons.top - 150))
    for i, key in enumerate(CONFIRM_TEXT):
        _blit_center(screen, _text(fonts.small, t(key)), (cx, buttons.top - 80 + i * 30))
