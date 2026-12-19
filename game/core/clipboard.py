"""Copiar y pedir texto: el portapapeles en desktop y los diálogos del navegador en la web.

Solo el adaptador, sin lógica del juego: el resto lo prueba reemplazando estas dos
funciones (game/core/save_transfer.py las llama por módulo para poder reemplazarlas).
"""

import json
import sys
from typing import Any

import pygame

# Copia con la API moderna; si el navegador la niega (dentro de un iframe, como en
# itch.io, sin permiso) o no existe, muestra el texto en un diálogo ya seleccionado para
# que el jugador lo copie a mano. El `.catch` evita un error en la consola.
_COPY_JS = """(function (c, m) {
  if (navigator.clipboard && navigator.clipboard.writeText) {
    navigator.clipboard.writeText(c).catch(function () { window.prompt(m, c); });
  } else {
    window.prompt(m, c);
  }
})(%s, %s)"""


def _window() -> Any:
    import platform  # noqa: PLC0415  # en pygbag, `platform.window` es el window de JS

    return platform.window  # type: ignore[attr-defined]  # lo agrega pygbag


def copy_text(text: str, fallback_message: str) -> None:
    """Copia `text` al portapapeles; en la web, si no se puede, lo muestra para copiarlo a mano."""
    if sys.platform == "emscripten":
        _window().eval(_COPY_JS % (json.dumps(text), json.dumps(fallback_message)))
        return
    pygame.scrap.init()
    pygame.scrap.put_text(text)


def ask_text(message: str) -> str | None:
    """Pide texto: diálogo del navegador en la web, contenido del portapapeles en desktop.

    Devuelve None si no hay nada (cancelado o vacío).
    """
    if sys.platform == "emscripten":
        answer = _window().prompt(message)
    else:
        pygame.scrap.init()
        answer = pygame.scrap.get_text()
    return str(answer) if answer else None
