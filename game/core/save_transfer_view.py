"""Estado de la pantalla "Guardado" (menú → Guardado): opciones, código y aviso. Sin lógica.

La pantalla usa su propio `Enum` como clave (no hace falta tocar `Screen`). Los pasos de
exportar e importar están en game/core/save_transfer.py.
"""

from dataclasses import dataclass, field
from enum import Enum, StrEnum, auto

from game.ui.menu import Selection


class SaveScreen(Enum):
    """Clave de la pantalla en `GameState.screen` y en los registros de entrada y dibujado."""

    SAVE_CODE = auto()


class SaveAction(Enum):
    EXPORT = auto()
    IMPORT = auto()
    BACK = auto()


class SaveStatus(StrEnum):
    """Último resultado; el valor completa la clave de texto `save_code.status.<valor>`."""

    EXPORTED = "exported"
    IMPORTED = "imported"
    INVALID = "invalid"
    CANCELLED = "cancelled"


@dataclass
class SaveTransferView:
    menu: Selection[SaveAction] = field(default_factory=lambda: Selection(list(SaveAction)))
    code: str | None = None  # el último código exportado, para mostrarlo en pantalla
    status: SaveStatus | None = None
