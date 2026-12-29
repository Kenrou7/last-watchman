"""Loop principal asíncrono (requerido por pygbag)."""

import asyncio

import pygame

from game.audio.playback import (
    configure_mixer,
    create_director,
    create_effects,
    music_input,
    play_effects,
)
from game.core import config
from game.core.debug import DebugState, debug_allowed
from game.core.hosts import current_host
from game.core.save import default_store
from game.core.state import GameState
from game.i18n import detect_language, t
from game.render.frame import Renderer
from game.telemetry.posthog import create_sender, web_anon_id
from game.ui.auto_pause import install_web_watch, web_left
from game.ui.controls import ALL_MOUSE_EVENTS, FINGER_EVENTS, handle_event
from game.ui.input import direction_from_keys
from game.ui.touch import is_portrait

STARTUP_IGNORED = (*ALL_MOUSE_EVENTS, *FINGER_EVENTS)


async def run(max_frames: int | None = None) -> GameState:
    """Corre el juego. Con max_frames corta después de esa cantidad (tests)."""
    configure_mixer()
    pygame.init()
    try:
        screen = pygame.display.set_mode((config.SCREEN_WIDTH, config.SCREEN_HEIGHT))
        clock = pygame.time.Clock()
        host = current_host()
        debug = DebugState(allowed=debug_allowed(host))
        sender = create_sender(host)  # None fuera de producción: no se mide nada
        state = GameState(
            store=default_store(),
            debug=debug,
            tutorial=True,
            sender=sender,
            distinct_id=web_anon_id() if sender is not None else "anonymous",
        )
        state.apply_language(detect_language())
        # La intro (solo la primera vez) y el menú son además la pantalla de "clic para
        # empezar" (pygbag la necesita para el foco)
        state.show_title()
        install_web_watch()
        renderer = Renderer()
        music = create_director()
        effects = create_effects()
        caption = ""
        portrait_check = 0.0
        startup = config.STARTUP_INPUT_GRACE

        while state.running:
            dt = clock.tick(config.FPS) / 1000.0
            if state.debug.active:
                state.debug.fps = clock.get_fps()
            startup -= dt
            for event in pygame.event.get():
                # El toque o clic de "Ready to start" de pygbag llega al juego: no abre un botón.
                if startup > 0 and event.type in STARTUP_IGNORED:
                    continue
                handle_event(state, event)
            if web_left():  # después de las teclas: ver game/ui/auto_pause.py
                state.pause_for_focus_loss()
            portrait_check -= dt
            if portrait_check <= 0:
                portrait_check = config.PORTRAIT_CHECK_EVERY
                state.set_portrait(is_portrait())
            move = state.touch.direction() if state.touch.stick else None
            if move is None:
                move = direction_from_keys(pygame.key.get_pressed())
            state.update(dt, move)
            state.telemetry.tick(dt)  # lotes de métricas pendientes (no hace nada sin cola)
            music.update(dt, music_input(state))
            play_effects(effects, state)
            if caption != (caption := t("game.title")):  # al elegir otro idioma en el menú
                pygame.display.set_caption(caption)
            renderer.draw(screen, state)
            pygame.display.flip()
            await asyncio.sleep(0)
            if max_frames is not None and state.frames >= max_frames:
                break
        return state
    finally:
        pygame.quit()
