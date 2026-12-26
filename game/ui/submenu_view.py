"""Claves de la pantalla de un submenú del menú de inicio (Historia, Opciones). Sin lógica.

La pantalla usa su propio `Enum` como clave (no hace falta tocar `Screen`). Abrirla y
cerrarla está en game/ui/submenu_flow.py.
"""

from enum import Enum, auto


class SubmenuScreen(Enum):
    """Clave de la pantalla en `GameState.screen` y en los registros de entrada y dibujado."""

    SUBMENU = auto()


class SubmenuOption(Enum):
    """ "Volver": va al final de todos los submenús, no hace falta registrarla."""

    BACK = auto()
