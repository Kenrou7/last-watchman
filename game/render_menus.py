"""Dibujado de menú de inicio, pausa y Game over. No modifica el estado."""

from dataclasses import dataclass

import pygame

from game import config
from game.menu import MenuOption, PauseOption, Selection
from game.render_hud import format_time
from game.state import GameState
from game.ui import menu_button_rects

MENU_LABELS = {MenuOption.PLAY: "Jugar", MenuOption.SHOP: "Tienda"}
PAUSE_LABELS = {PauseOption.RESUME: "Continuar", PauseOption.MENU: "Volver al menú"}
MENU_HINT = "Clic o Enter para elegir · T: tienda"
PAUSE_HINT = "Esc o P para continuar · volver al menú guarda las monedas juntadas"
GAME_OVER_HINT = "R o Enter: jugar de nuevo · T: tienda · M o Esc: menú"


@dataclass(frozen=True)
class Fonts:
    small: pygame.font.Font
    mid: pygame.font.Font
    big: pygame.font.Font


def summary_lines(state: GameState) -> list[str]:
    s = state.summary()
    return [
        f"Tiempo sobrevivido: {format_time(s['time'])}",
        f"Nivel alcanzado: {s['level']}",
        f"Enemigos eliminados: {s['kills']}",
        f"Monedas ganadas: {s['coins']}  (total: {state.total_coins})",
    ]


def _blit_center(screen: pygame.Surface, surf: pygame.Surface, center: tuple[int, int]) -> None:
    screen.blit(surf, surf.get_rect(center=center))


def _text(font: pygame.font.Font, text: str) -> pygame.Surface:
    return font.render(text, True, config.TEXT_COLOR)


def _draw_buttons(
    screen: pygame.Surface, menu: Selection, labels: dict, font: pygame.font.Font
) -> pygame.Rect:
    """Dibuja los botones del menú y devuelve el rectángulo que los contiene."""
    w, h = screen.get_size()
    rects = menu_button_rects(w, h, len(menu.items))
    for i, (option, rect) in enumerate(zip(menu.items, rects, strict=True)):
        pygame.draw.rect(screen, config.UPGRADE_CARD_BG, rect, border_radius=12)
        if i == menu.selected:
            pygame.draw.rect(screen, config.UPGRADE_CARD_SELECTED, rect, 4, border_radius=12)
        _blit_center(screen, _text(font, labels[option]), rect.center)
    return rects[0].unionall(rects[1:])


def draw_main_menu(screen: pygame.Surface, state: GameState, fonts: Fonts) -> None:
    cx = screen.get_width() // 2
    buttons = _draw_buttons(screen, state.main_menu, MENU_LABELS, fonts.mid)
    _blit_center(screen, _text(fonts.big, config.TITLE), (cx, buttons.top - 110))
    coins = fonts.small.render(f"Monedas: {state.total_coins}", True, config.COIN_COLOR)
    _blit_center(screen, coins, (cx, buttons.top - 45))
    _blit_center(screen, _text(fonts.small, MENU_HINT), (cx, buttons.bottom + 40))
    _blit_center(screen, _text(fonts.small, config.CONTROLS_TEXT), (cx, buttons.bottom + 80))


def draw_pause(screen: pygame.Surface, state: GameState, fonts: Fonts) -> None:
    cx = screen.get_width() // 2
    buttons = _draw_buttons(screen, state.pause_menu, PAUSE_LABELS, fonts.mid)
    _blit_center(screen, _text(fonts.big, "PAUSA"), (cx, buttons.top - 80))
    _blit_center(screen, _text(fonts.small, PAUSE_HINT), (cx, buttons.bottom + 40))


def draw_game_over(screen: pygame.Surface, state: GameState, fonts: Fonts) -> None:
    cx, cy = screen.get_rect().center
    _blit_center(screen, _text(fonts.big, "GAME OVER"), (cx, cy - 150))
    y = cy - 80
    for line in summary_lines(state):
        _blit_center(screen, _text(fonts.mid, line), (cx, y))
        y += 44
    _blit_center(screen, _text(fonts.small, GAME_OVER_HINT), (cx, y + 30))
