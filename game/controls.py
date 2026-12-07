"""Traduce eventos de pygame en acciones sobre el estado.

Separado del loop para poder testear teclado y mouse con eventos sintéticos.
"""

from collections.abc import Callable, Container
from typing import Protocol

import pygame

from game import config
from game.cheats import apply_cheat
from game.input import (
    CHEAT_KEYS,
    CHOICE_KEYS,
    CONFIRM_KEYS,
    DEBUG_HELP_KEYS,
    DEBUG_TOGGLE_KEYS,
    LANGUAGE_KEYS,
    MENU_KEYS,
    MUTE_KEYS,
    NEXT_KEYS,
    PAUSE_KEYS,
    PREV_KEYS,
    SHOP_BACK_KEYS,
    SHOP_BUY_KEYS,
    SHOP_KEYS,
    SKILL_KEYS,
    SKIP_TUTORIAL_KEYS,
    START_LEVEL_KEYS,
    is_restart_key,
)
from game.menu import ConfirmOption, MenuOption, PauseOption, Screen
from game.state import GameState
from game.touch import finger_pos, pause_button_rect, skill_button_at, tutorial_skip_rect
from game.ui import (
    main_menu_rects,
    menu_button_rects,
    shop_back_rect,
    shop_row_rects,
    upgrade_card_rects,
)

MOUSE_EVENTS = (pygame.MOUSEMOTION, pygame.MOUSEBUTTONDOWN)
ALL_MOUSE_EVENTS = (*MOUSE_EVENTS, pygame.MOUSEBUTTONUP, pygame.MOUSEWHEEL)
FINGER_EVENTS = (pygame.FINGERDOWN, pygame.FINGERMOTION, pygame.FINGERUP)


class Navigable(Protocol):
    """Menú con una opción elegida (Selection, LevelUpChoices)."""

    @property
    def selected(self) -> int: ...

    def select(self, index: int) -> None: ...

    def move_selection(self, delta: int) -> None: ...


def handle_event(state: GameState, event: pygame.event.Event) -> None:
    if event.type == pygame.QUIT:
        state.quit()
        return
    if event.type in FINGER_EVENTS:
        _handle_finger(state, event)
        return
    if event.type in ALL_MOUSE_EVENTS and state.touch.ignores_mouse(event):
        return  # el clic que el navegador arma a partir de un toque: ya se usó el toque
    if _is_key(event, MUTE_KEYS):
        state.toggle_mute()
        return
    if _handle_debug(state, event) or _handle_tutorial(state, event):
        return
    _HANDLERS[state.screen](state, event)


def _handle_debug(state: GameState, event: pygame.event.Event) -> bool:
    """F1 y F2 en cualquier pantalla; con debug activo, letras = trucos. True si lo usó."""
    debug = state.debug
    if _is_key(event, DEBUG_TOGGLE_KEYS):
        debug.toggle()
        return True
    if not debug.active:
        return False
    if _is_key(event, DEBUG_HELP_KEYS):
        debug.toggle_help()
        return True
    if state.screen is Screen.MENU and _is_key(event, START_LEVEL_KEYS):
        shift = getattr(event, "mod", 0) & pygame.KMOD_SHIFT
        step = config.DEBUG_START_LEVEL_BIG_STEP if shift else 1
        debug.change_start_level(START_LEVEL_KEYS[event.key] * step)
        return True
    if _is_key(event, CHEAT_KEYS) and state.in_play:
        apply_cheat(state, CHEAT_KEYS[event.key])
        return True
    return False


def _handle_tutorial(state: GameState, event: pygame.event.Event) -> bool:
    """Con un cartel del tutorial: S lo saltea y Enter, Espacio o clic siguen. True si lo usó.

    Los carteles que piden una acción ("Poné pausa con Esc") dejan pasar las teclas
    a la pantalla de abajo; los demás se quedan con todo: la partida está frenada.
    """
    step = state.tutorial_step
    if step is None:
        return False
    if _is_key(event, SKIP_TUTORIAL_KEYS):
        state.skip_tutorial()
        return True
    if step.action is not None:
        return False
    if _is_key(event, CONFIRM_KEYS) or (event.type == pygame.MOUSEBUTTONDOWN and event.button == 1):
        state.advance_tutorial()
    return True


def _navigate(
    event: pygame.event.Event,
    menu: Navigable,
    rects: list[pygame.Rect],
    activate: Callable[[int], object],
) -> None:
    """Flechas mueven y Enter activa; pasar el mouse selecciona y el clic izquierdo activa."""
    if event.type in MOUSE_EVENTS:
        for i, rect in enumerate(rects):
            if rect.collidepoint(event.pos):
                menu.select(i)
                if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                    activate(i)
                return
    elif event.type == pygame.KEYDOWN:
        if event.key in PREV_KEYS:
            menu.move_selection(-1)
        elif event.key in NEXT_KEYS:
            menu.move_selection(1)
        elif event.key in CONFIRM_KEYS:
            activate(menu.selected)


def _is_click(event: pygame.event.Event) -> bool:
    return event.type == pygame.MOUSEBUTTONDOWN and event.button == 1


def _is_key(event: pygame.event.Event, keys: Container[int]) -> bool:
    return event.type == pygame.KEYDOWN and event.key in keys


def _button_rects(n: int) -> list[pygame.Rect]:
    return menu_button_rects(config.SCREEN_WIDTH, config.SCREEN_HEIGHT, n)


# --- Menú de inicio y Game over ----------------------------------------------


def _handle_main_menu(state: GameState, event: pygame.event.Event) -> None:
    if _is_key(event, SHOP_KEYS):
        state.open_shop()
        return
    if _is_key(event, LANGUAGE_KEYS):
        state.cycle_language()
        return
    menu = state.main_menu
    _navigate(
        event,
        menu,
        main_menu_rects(config.SCREEN_WIDTH, config.SCREEN_HEIGHT, len(menu.items)),
        lambda i: _MENU_ACTIONS[menu.items[i]](state),
    )


def _handle_intro(state: GameState, event: pygame.event.Event) -> None:
    """Cualquier tecla o clic saltea la intro."""
    if event.type in (pygame.KEYDOWN, pygame.MOUSEBUTTONDOWN):
        state.skip_intro()


def _handle_finale(state: GameState, event: pygame.event.Event) -> None:
    """Cualquier tecla o clic saltea el final: la partida sigue."""
    if event.type in (pygame.KEYDOWN, pygame.MOUSEBUTTONDOWN):
        state.skip_finale()


def _handle_book(state: GameState, event: pygame.event.Event) -> None:
    """Libro de guardia: flechas hojean, Esc vuelve al menú. El clic (o toque) pasa a la
    siguiente y en la última vuelve al menú: en el celular no hay Esc."""
    book = state.book
    if _is_key(event, MENU_KEYS):
        state.show_menu()
    elif event.type == pygame.KEYDOWN and event.key in PREV_KEYS:
        book.move_selection(-1)
    elif event.type == pygame.KEYDOWN and event.key in NEXT_KEYS:
        book.move_selection(1)
    elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
        if book.selected == len(book.items) - 1:
            state.show_menu()
        else:
            book.move_selection(1)


def _is_dismiss(event: pygame.event.Event) -> bool:
    """Enter, Espacio o clic izquierdo: cierra un cartel (bienvenida, página del libro)."""
    return _is_key(event, CONFIRM_KEYS) or (
        event.type == pygame.MOUSEBUTTONDOWN and event.button == 1
    )


def _handle_game_over(state: GameState, event: pygame.event.Event) -> None:
    """ "Caíste": durante la cuenta, Esc va al menú, T a la tienda y R/Enter sigue ya."""
    if _is_key(event, SHOP_KEYS):
        state.open_shop()
    elif _is_key(event, MENU_KEYS):
        state.show_menu()
    elif (event.type == pygame.KEYDOWN and is_restart_key(event.key)) or (
        _is_click(event)
        and state.restart_timer <= config.RESTART_DELAY - config.GAME_OVER_TAP_GRACE
    ):
        state.continue_run()  # al morir se guardó el progreso: se sigue desde el punto de guardado


def _handle_confirm_new(state: GameState, event: pygame.event.Event) -> None:
    """ "¿Partida nueva?": Esc o Cancelar vuelven al menú sin borrar nada."""
    if _is_key(event, MENU_KEYS):
        state.show_menu()
        return
    menu = state.confirm_menu
    _navigate(
        event,
        menu,
        _button_rects(len(menu.items)),
        lambda i: _CONFIRM_ACTIONS[menu.items[i]](state),
    )


# --- Partida: pausa y mejoras ------------------------------------------------


def _handle_playing(state: GameState, event: pygame.event.Event) -> None:
    if state.choosing:
        _handle_choice(state, event)
    elif state.paused:
        _handle_pause(state, event)
    elif state.welcoming:
        if _is_dismiss(event):
            state.dismiss_welcome()
    elif state.reading:
        if _is_dismiss(event):
            state.close_page()
    elif _is_key(event, PAUSE_KEYS):
        state.toggle_pause()
    elif _is_key(event, SKILL_KEYS):
        state.use_skill(SKILL_KEYS[event.key])


def _handle_pause(state: GameState, event: pygame.event.Event) -> None:
    if _is_key(event, PAUSE_KEYS):
        state.toggle_pause()
        return
    menu = state.pause_menu
    _navigate(
        event,
        menu,
        _button_rects(len(menu.items)),
        lambda i: _PAUSE_ACTIONS[menu.items[i]](state),
    )


def _handle_choice(state: GameState, event: pygame.event.Event) -> None:
    menu = state.active_offer
    offer = menu.offer
    if offer is None:
        return
    if _is_key(event, PAUSE_KEYS):  # vuelve a la pausa: lo que falta queda pendiente
        state.close_pending()
        return
    if _is_key(event, CHOICE_KEYS):
        state.choose(CHOICE_KEYS[event.key])
        return
    rects = upgrade_card_rects(config.SCREEN_WIDTH, config.SCREEN_HEIGHT, len(offer))
    _navigate(event, menu, rects, state.choose)


# --- Celular ------------------------------------------------------------------


def _handle_finger(state: GameState, event: pygame.event.Event) -> None:
    """Jugando: joystick, botones de habilidad y pausa. En el resto, un toque es un clic."""
    touch = state.touch
    touch.touched()
    pos = finger_pos(event)
    if event.type == pygame.FINGERMOTION:
        touch.move_stick(event.finger_id, pos)
    elif event.type == pygame.FINGERUP:
        touch.release(event.finger_id)
    elif _tutorial_tap(state, pos):
        return
    elif (
        state.screen is Screen.PLAYING
        and not state.welcoming
        and not state.reading  # la página se cierra con un toque
        and (state.choosing or not state.paused)
    ):
        _finger_down_playing(state, event.finger_id, pos)
    else:
        _tap(state, pos)


def _tutorial_tap(state: GameState, pos: tuple[float, float]) -> bool:
    """Con un cartel: su botón lo saltea y, si no pide una acción, tocar sigue. True si lo usó."""
    step = state.tutorial_step
    if step is None:
        return False
    if tutorial_skip_rect(config.SCREEN_HEIGHT).collidepoint(pos):
        state.skip_tutorial()
        return True
    if step.action is not None:
        return False  # "Tocá el botón de pausa": el toque va a la pantalla de abajo
    state.advance_tutorial()
    return True


def _finger_down_playing(state: GameState, finger: int, pos: tuple[float, float]) -> None:
    w, h = config.SCREEN_WIDTH, config.SCREEN_HEIGHT
    if pause_button_rect(w).collidepoint(pos):
        state.touch.release_all()
        if state.choosing:
            state.close_pending()
        else:
            state.toggle_pause()
    elif state.choosing:
        _tap(state, pos)
    elif (slot := skill_button_at(pos, len(state.skills.slots), w, h)) is not None:
        state.use_skill(slot)
    else:
        state.touch.start_stick(finger, pos)


def _tap(state: GameState, pos: tuple[float, float]) -> None:
    """Un toque fuera de la partida: pasar el mouse por ahí y hacer clic."""
    point = (round(pos[0]), round(pos[1]))
    for etype in (pygame.MOUSEMOTION, pygame.MOUSEBUTTONDOWN):
        _HANDLERS[state.screen](state, pygame.event.Event(etype, pos=point, button=1))


# --- Tienda ------------------------------------------------------------------


def _handle_shop(state: GameState, event: pygame.event.Event) -> None:
    shop = state.shop
    if _is_key(event, SHOP_BACK_KEYS) or (
        _is_click(event)
        and shop_back_rect(config.SCREEN_WIDTH, config.SCREEN_HEIGHT, len(shop.items)).collidepoint(
            event.pos
        )
    ):
        state.close_shop()
    elif _is_key(event, SHOP_BUY_KEYS) and SHOP_BUY_KEYS[event.key] < len(shop.items):
        shop.select(SHOP_BUY_KEYS[event.key])
        state.buy_permanent(shop.current)
    else:
        rects = shop_row_rects(config.SCREEN_WIDTH, config.SCREEN_HEIGHT, len(shop.items))
        _navigate(event, shop, rects, lambda i: state.buy_permanent(shop.items[i]))


_MENU_ACTIONS: dict[MenuOption, Callable[[GameState], None]] = {
    MenuOption.CONTINUE: GameState.continue_run,
    MenuOption.PLAY: GameState.play,
    MenuOption.SHOP: GameState.open_shop,
    MenuOption.STORY: GameState.show_intro,
    MenuOption.BOOK: GameState.open_book,
    MenuOption.TUTORIAL: GameState.replay_tutorial,
    MenuOption.LANGUAGE: GameState.cycle_language,
}
_CONFIRM_ACTIONS: dict[ConfirmOption, Callable[[GameState], None]] = {
    ConfirmOption.CANCEL: GameState.show_menu,
    ConfirmOption.CONFIRM: GameState.new_game,
}
_PAUSE_ACTIONS: dict[PauseOption, Callable[[GameState], None]] = {
    PauseOption.RESUME: GameState.toggle_pause,
    PauseOption.UPGRADES: GameState.open_pending,
    PauseOption.SHOP: GameState.open_run_shop,
    PauseOption.VOLUME: GameState.cycle_volume,
    PauseOption.MENU: GameState.abandon_run,
}

_HANDLERS: dict[Screen, Callable[[GameState, pygame.event.Event], None]] = {
    Screen.MENU: _handle_main_menu,
    Screen.PLAYING: _handle_playing,
    Screen.GAME_OVER: _handle_game_over,
    Screen.SHOP: _handle_shop,
    Screen.CONFIRM_NEW: _handle_confirm_new,
    Screen.INTRO: _handle_intro,
    Screen.BOOK: _handle_book,
    Screen.FINALE: _handle_finale,
}
