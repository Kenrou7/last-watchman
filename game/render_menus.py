"""Dibujado de menú de inicio, pausa y Game over. No modifica el estado."""

from dataclasses import dataclass

import pygame

from game import config
from game import palette as pal
from game.audio_settings import AudioSettings
from game.menu import ConfirmOption, MenuOption, PauseOption, Selection
from game.numbers import compact
from game.render_hud import format_time
from game.state import GameState
from game.ui import menu_button_rects

BUTTON_PADDING = 20  # px libres a los costados del texto de un botón
CONFIRM_LABELS = {ConfirmOption.CANCEL: "Cancelar", ConfirmOption.CONFIRM: "Borrar y empezar"}
CONFIRM_TEXT = (
    "Se borran el punto de guardado y el progreso del jugador.",
    "Las monedas y las mejoras de la tienda se conservan.",
)
MENU_HINT = "Clic o Enter para elegir · T: tienda · M: silenciar música"
PAUSE_HINT = "Esc o P para continuar · volver al menú guarda las monedas juntadas"
GAME_OVER_HINT = "R o Enter: continuar · T: tienda · Esc: menú"


@dataclass(frozen=True)
class Fonts:
    small: pygame.font.Font
    mid: pygame.font.Font
    big: pygame.font.Font


def menu_labels(state: GameState) -> dict[MenuOption, str]:
    """Con progreso guardado: "Continuar (nivel de juego 11 · jugador 34)" y "Partida nueva"."""
    progress = state.profile.progress
    player_level = 1 if progress is None else progress.player_level
    return {
        MenuOption.CONTINUE: (
            f"Continuar (nivel de juego {state.continue_level} · jugador {player_level})"
        ),
        MenuOption.PLAY: _play_label(state),
        MenuOption.SHOP: "Tienda",
    }


def volume_label(audio: AudioSettings) -> str:
    """ "Música: 60 %", o "Música: silencio (M)" si está silenciada."""
    return "Música: silencio (M)" if audio.muted else f"Música: {round(audio.volume * 100)} %"


def pause_labels(state: GameState) -> dict[PauseOption, str]:
    return {
        PauseOption.RESUME: "Continuar",
        PauseOption.VOLUME: volume_label(state.profile.audio),
        PauseOption.MENU: "Volver al menú",
    }


def _play_label(state: GameState) -> str:
    label = "Partida nueva" if state.has_progress else "Jugar"
    if state.debug.active:  # nivel de inicio elegido con las flechas
        label += f" < nivel {state.debug.start_level} >"
    return label


def summary_lines(state: GameState) -> list[str]:
    s = state.summary()
    return [
        f"Tiempo sobrevivido: {format_time(s['time'])}",
        f"Nivel de juego alcanzado: {s['game_level']}",
        f"Nivel de jugador: {s['level']}",
        f"Enemigos eliminados: {s['kills']}",
        f"Monedas ganadas: {s['coins']}  (total: {compact(state.total_coins)})",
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
    screen: pygame.Surface, menu: Selection, labels: dict, fonts: Fonts
) -> pygame.Rect:
    """Dibuja los botones del menú y devuelve el rectángulo que los contiene.

    Un texto que no entra en el botón ("Continuar (nivel de juego 11 · jugador 34)")
    va con la fuente chica.
    """
    w, h = screen.get_size()
    rects = menu_button_rects(w, h, len(menu.items))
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
    buttons = _draw_buttons(screen, state.main_menu, menu_labels(state), fonts)
    title = fonts.big.render(config.TITLE, True, pal.ACCENT)
    title_y = buttons.top - 135
    _blit_center(screen, title, (cx, title_y))
    _blit_center(screen, hero, (cx, title_y - title.get_height() // 2 - hero.get_height() // 2))
    subtitle = fonts.small.render(config.SUBTITLE, True, pal.TEXT_DIM)
    _blit_center(screen, subtitle, (cx, title_y + 50))
    coins = fonts.small.render(f"Monedas: {compact(state.total_coins)}", True, pal.GOLD)
    _blit_center(screen, coins, (cx, buttons.top - 30))
    _blit_center(screen, _text(fonts.small, MENU_HINT), (cx, buttons.bottom + 40))
    _blit_center(screen, _text(fonts.small, config.CONTROLS_TEXT), (cx, buttons.bottom + 80))


def draw_pause(screen: pygame.Surface, state: GameState, fonts: Fonts) -> None:
    cx = screen.get_width() // 2
    buttons = _draw_buttons(screen, state.pause_menu, pause_labels(state), fonts)
    _blit_center(screen, fonts.big.render("PAUSA", True, pal.ACCENT), (cx, buttons.top - 80))
    _blit_center(screen, _text(fonts.small, PAUSE_HINT), (cx, buttons.bottom + 40))
    _blit_center(screen, _text(fonts.small, config.CONTROLS_TEXT), (cx, buttons.bottom + 80))


def draw_game_over(screen: pygame.Surface, state: GameState, fonts: Fonts) -> None:
    cx, cy = screen.get_rect().center
    _blit_center(screen, fonts.big.render("GAME OVER", True, pal.ACCENT), (cx, cy - 150))
    y = cy - 80
    for line in summary_lines(state):
        _blit_center(screen, _text(fonts.mid, line), (cx, y))
        y += 44
    _blit_center(screen, _text(fonts.small, GAME_OVER_HINT), (cx, y + 30))


def draw_confirm_new(screen: pygame.Surface, state: GameState, fonts: Fonts) -> None:
    """ "¿Partida nueva?": avisa qué se borra y qué no."""
    cx = screen.get_width() // 2
    buttons = _draw_buttons(screen, state.confirm_menu, CONFIRM_LABELS, fonts)
    title = fonts.big.render("¿Partida nueva?", True, pal.ACCENT)
    _blit_center(screen, title, (cx, buttons.top - 150))
    for i, line in enumerate(CONFIRM_TEXT):
        _blit_center(screen, _text(fonts.small, line), (cx, buttons.top - 80 + i * 30))
