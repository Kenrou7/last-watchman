"""Traduce eventos de pygame en acciones sobre el estado.

Separado del loop para poder testear teclado y mouse con eventos sintéticos. Acá
quedan lo que vale en cualquier pantalla (salir, silencio, debug) y los toques del
celular; lo de cada pantalla está en game/ui/scenes/ (registro en game/ui/scene_input.py).
"""

import pygame

from game.core import config
from game.core.cheats import apply_cheat
from game.core.state import GameState
from game.ui.auto_pause import FOCUS_LOST_EVENTS
from game.ui.events import ALL_MOUSE_EVENTS, FINGER_EVENTS, is_key
from game.ui.input import (
    CHEAT_KEYS,
    DEBUG_HELP_KEYS,
    DEBUG_TOGGLE_KEYS,
    MUTE_KEYS,
    PANEL_KEYS,
    START_LEVEL_KEYS,
)
from game.ui.menu import Screen
from game.ui.scene_input import SCENE_INPUT
from game.ui.touch import finger_pos, pause_button_rect, skill_button_at
from game.ui.tutorial_input import handle_tutorial_event, tutorial_tap

__all__ = ["ALL_MOUSE_EVENTS", "FINGER_EVENTS", "handle_event"]


def handle_event(state: GameState, event: pygame.event.Event) -> None:
    if event.type == pygame.QUIT:
        state.quit()
        return
    if event.type in FOCUS_LOST_EVENTS:
        state.pause_for_focus_loss()
        return
    if event.type in FINGER_EVENTS:
        _handle_finger(state, event)
        return
    if event.type in ALL_MOUSE_EVENTS and state.touch.ignores_mouse(event):
        return  # el clic que el navegador arma a partir de un toque: ya se usó el toque
    if is_key(event, MUTE_KEYS):
        state.toggle_mute()
        return
    if _handle_debug(state, event) or handle_tutorial_event(state, event):
        return
    SCENE_INPUT.get(state.screen)(state, event)


def _handle_debug(state: GameState, event: pygame.event.Event) -> bool:
    """F1 y F2 en cualquier pantalla; con debug activo, letras = trucos. True si lo usó."""
    debug = state.debug
    if is_key(event, DEBUG_TOGGLE_KEYS):
        debug.toggle()
        return True
    if not debug.active:
        return False
    if is_key(event, DEBUG_HELP_KEYS):
        debug.toggle_help()
        return True
    if state.screen is Screen.MENU and is_key(event, START_LEVEL_KEYS):
        shift = getattr(event, "mod", 0) & pygame.KMOD_SHIFT
        step = config.DEBUG_START_LEVEL_BIG_STEP if shift else 1
        debug.change_start_level(START_LEVEL_KEYS[event.key] * step)
        return True
    return state.in_play and _handle_debug_in_play(state, event)


def _handle_debug_in_play(state: GameState, event: pygame.event.Event) -> bool:
    """Trucos y paneles de datos: solo jugando de verdad, y no pausan."""
    if is_key(event, CHEAT_KEYS):
        apply_cheat(state, CHEAT_KEYS[event.key])
        return True
    if is_key(event, PANEL_KEYS):
        state.debug.toggle_panel(PANEL_KEYS[event.key])
        return True
    return False


# --- Celular ------------------------------------------------------------------


def _handle_finger(state: GameState, event: pygame.event.Event) -> None:
    """Jugando: joystick, botones de habilidad y pausa. En el resto, un toque es un clic."""
    touch = state.touch
    touch.touched()
    pos = finger_pos(event)
    if event.type == pygame.FINGERMOTION:
        touch.move_stick(event.finger_id, pos)
        if state.screen is not Screen.PLAYING:
            SCENE_INPUT.get(state.screen)(state, event)  # arrastrar para recorrer una lista
    elif event.type == pygame.FINGERUP:
        touch.release(event.finger_id)
    elif tutorial_tap(state, pos):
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
    handler = SCENE_INPUT.get(state.screen)
    for etype in (pygame.MOUSEMOTION, pygame.MOUSEBUTTONDOWN):
        handler(state, pygame.event.Event(etype, pos=point, button=1))
