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
from game.render.outline import OutlinedTextCache
from game.ui import ui_config
from game.ui.layout import main_menu_hint_ys, main_menu_rects, menu_button_rects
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


def _blit_center(
    screen: pygame.Surface, surf: pygame.Surface, center: tuple[int, int]
) -> pygame.Rect:
    rect = surf.get_rect(center=center)
    screen.blit(surf, rect)
    return rect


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


@dataclass(frozen=True)
class MainMenuRects:
    """Dónde quedó cada parte del menú de inicio (para verificar que todo entra)."""

    hero: pygame.Rect
    title: pygame.Rect
    subtitle: pygame.Rect
    coins: pygame.Rect
    buttons: pygame.Rect
    hints: tuple[pygame.Rect, ...]  # de arriba abajo

    def all(self) -> list[pygame.Rect]:
        return [self.hero, self.title, self.subtitle, self.coins, self.buttons, *self.hints]


def draw_main_menu(
    screen: pygame.Surface,
    state: GameState,
    fonts: Fonts,
    hero: pygame.Surface,
    texts: OutlinedTextCache,
) -> MainMenuRects:
    """Menú de inicio: el sereno, el título, las monedas, los botones y las ayudas.

    Todo se ubica a partir de los botones, anclados abajo (game/ui/layout.py). El
    subtítulo y las monedas van con contorno (`texts`): el fondo tiene piedra clara.
    """
    cx = screen.get_width() // 2
    labels = menu_labels(state)
    buttons = _draw_buttons(screen, state.main_menu, labels, fonts, main_menu_rects)
    title = fonts.big.render(t("game.title"), True, pal.ACCENT)
    title_rect = _blit_center(screen, title, (cx, buttons.top - ui_config.MAIN_MENU_TITLE_GAP))
    hero_rect = hero.get_rect(midbottom=(cx, title_rect.top))
    screen.blit(hero, hero_rect)
    subtitle_key = "menu.dawn" if state.profile.completed else "game.subtitle"
    subtitle = texts.get("subtitle", t(subtitle_key), pal.TEXT_DIM)
    subtitle_y = buttons.top - ui_config.MAIN_MENU_SUBTITLE_GAP
    subtitle_rect = _blit_center(screen, subtitle, (cx, subtitle_y))
    coins = texts.get("coins", menu_status(state), pal.GOLD)
    coins_rect = _blit_center(screen, coins, (cx, buttons.top - ui_config.MAIN_MENU_COINS_GAP))
    hint_keys = ("menu.hint", "game.controls")
    hints = tuple(
        _blit_center(screen, _text(fonts.small, hint(state.touch, key)), (cx, y))
        for key, y in zip(hint_keys, main_menu_hint_ys(buttons.bottom), strict=True)
    )
    return MainMenuRects(hero_rect, title_rect, subtitle_rect, coins_rect, buttons, hints)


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
