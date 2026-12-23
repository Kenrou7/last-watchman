"""Pausa automática cuando el jugador sale de la partida (carta 69). Sin dibujado.

En el navegador, Esc sale de pantalla completa y la página no lo puede impedir; por eso
la partida se pausa sola cuando el jugador la deja de ver o de manejar, y P queda como
la pausa que no sale de pantalla completa. Dos fuentes, las dos idempotentes:

- **Eventos de ventana de pygame** (desktop, y en la web si SDL los manda): perder el
  foco, minimizar u ocultar la ventana.
- **Web:** `install_web_watch()` suma listeners de JS que levantan una bandera al perder
  el foco la página o el iframe (`blur`), al ocultarse la pestaña (`visibilitychange`) y
  al salir de pantalla completa (`fullscreenchange`, o un `resize` que deja de ocupar
  toda la pantalla: dentro del iframe de itch.io la pantalla completa es del iframe y su
  documento no recibe `fullscreenchange`). El loop la lee y la limpia con `web_left()`
  en cada frame, aunque se esté en un menú, para no arrastrar una salida vieja.

Si Esc sale de pantalla completa y además llega como tecla, `AutoPause.swallows` la
descarta durante `AUTO_PAUSE_ESC_GRACE` segundos: la pausa queda una sola vez.
"""

import math
import sys
import time
from dataclasses import dataclass
from typing import Any

import pygame

from game.ui import ui_config

# Perder el foco, minimizar u ocultar la ventana. WINDOWHIDDEN también lo manda SDL en
# la web cuando la pestaña queda oculta.
FOCUS_LOST_EVENTS = (pygame.WINDOWFOCUSLOST, pygame.WINDOWMINIMIZED, pygame.WINDOWHIDDEN)
# La única tecla de pausa que además sale de pantalla completa en el navegador.
FULLSCREEN_EXIT_KEY = pygame.K_ESCAPE

# La función que el JS de abajo deja en el window (la usa también scripts/web_smoke.py).
_TAKE = "lwTakeAutoPause"
_WATCH_JS = """(function () {
  if (window.lwTakeAutoPause) { return; }
  var left = false;
  function leave() { left = true; }
  function full() {
    return !!document.fullscreenElement
      || (window.innerWidth >= screen.width && window.innerHeight >= screen.height);
  }
  var wasFull = full();
  function check() { var now = full(); if (wasFull && !now) { leave(); } wasFull = now; }
  window.addEventListener("blur", leave);
  document.addEventListener("visibilitychange", function () { if (document.hidden) { leave(); } });
  document.addEventListener("fullscreenchange", check);
  window.addEventListener("resize", check);
  window.lwTakeAutoPause = function () { var v = left; left = false; return v; };
})()"""


@dataclass
class AutoPause:
    """Cuándo fue la última pausa automática, para no deshacerla con el Esc que la causó."""

    paused_at: float = -math.inf  # time.monotonic()

    def mark(self, now: float | None = None) -> None:
        self.paused_at = time.monotonic() if now is None else now

    def swallows(self, event: pygame.event.Event, now: float | None = None) -> bool:
        """Esc justo después de una pausa automática: es el que salió de pantalla completa."""
        if event.type != pygame.KEYDOWN or event.key != FULLSCREEN_EXIT_KEY:
            return False
        now = time.monotonic() if now is None else now
        return now - self.paused_at < ui_config.AUTO_PAUSE_ESC_GRACE


def _window() -> Any:
    import platform  # noqa: PLC0415  # en pygbag, `platform.window` es el window de JS

    return platform.window  # type: ignore[attr-defined]  # lo agrega pygbag


def install_web_watch() -> None:
    """En el navegador, suma los listeners de salida (una sola vez). En desktop, nada."""
    if sys.platform == "emscripten":
        _window().eval(_WATCH_JS)


def web_left() -> bool:
    """True si desde la última consulta el jugador salió de la página (y limpia la marca)."""
    if sys.platform != "emscripten":
        return False
    return bool(getattr(_window(), _TAKE)())
