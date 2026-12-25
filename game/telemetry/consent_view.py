"""Estado de la pantalla de permiso de métricas. Sin lógica.

Usa su propio `Enum` como clave de pantalla (no hace falta tocar `Screen`). Las
respuestas están en game/telemetry/telemetry_flow.py.
"""

from enum import Enum, auto

from game.ui.menu import Selection


class ConsentScreen(Enum):
    """Clave de la pantalla en `GameState.screen` y en los registros de entrada y dibujado."""

    ASK = auto()


class ConsentOption(Enum):
    YES = auto()
    NO = auto()


def consent_menu() -> Selection[ConsentOption]:
    """[Sí, No] con "No" elegido: apretar Enter sin leer no da el permiso."""
    menu = Selection([ConsentOption.YES, ConsentOption.NO])
    menu.select(1)
    return menu
