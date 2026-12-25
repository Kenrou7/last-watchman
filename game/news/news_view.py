"""Estado de la pantalla "Novedades" (menú → Novedades): hasta dónde se recorrió. Sin lógica.

La pantalla usa su propio `Enum` como clave (no hace falta tocar `Screen`). Abrirla y
recorrerla está en game/news/news_flow.py.
"""

from dataclasses import dataclass
from enum import Enum, auto


class NewsScreen(Enum):
    """Clave de la pantalla en `GameState.screen` y en los registros de entrada y dibujado."""

    NEWS = auto()


class NewsOption(Enum):
    """Clave de la opción "Novedades" en el menú de inicio."""

    OPEN = auto()


@dataclass
class NewsView:
    scroll: int = 0  # líneas ocultas arriba
    max_scroll: int = 0  # el dibujado lo calcula: depende de cuánto texto ocupa cada cambio
    drag: float = 0.0  # px arrastrados que todavía no completan una línea
