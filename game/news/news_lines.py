"""Las novedades como una lista plana de líneas para mostrar y recorrer. Lógica pura.

El texto se corta por palabras con una función `measure` (px de un texto), así los tests
no necesitan fuentes. Nunca se achica la letra: lo que no entra en una línea pasa a la
siguiente.
"""

import datetime
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from enum import Enum, auto

from game import i18n
from game.news.news_defs import NewsEntry
from game.news.news_groups import group_entry
from game.render.text import wrap_lines

BULLET = "• "


class LineKind(Enum):
    SPACE = auto()  # renglón en blanco entre salidas
    DATE = auto()  # título de la salida
    GROUP = auto()  # "Nuevo", "Arreglos"…
    ITEM = auto()  # primera línea de un cambio (lleva la viñeta)
    CONTINUATION = auto()  # el resto de un cambio largo, alineado con el texto


@dataclass(frozen=True)
class DisplayLine:
    kind: LineKind
    text: str


def format_date(date: datetime.date, lang: str) -> str:
    """Fecha larga: "25 de diciembre de 2026" / "December 25, 2026", con los meses de i18n."""
    strings = i18n.LANGUAGES[lang]
    return strings["news.date"].format(
        day=date.day, month=strings[f"news.month.{date.month}"], year=date.year
    )


def build_lines(
    entries: Sequence[NewsEntry], lang: str, max_width: int, measure: Callable[[str], int]
) -> list[DisplayLine]:
    """Fecha, grupos y cambios de cada salida; los cambios cortados para `max_width` px."""
    strings = i18n.LANGUAGES[lang]
    text_width = max_width - measure(BULLET)
    lines: list[DisplayLine] = []
    for i, entry in enumerate(entries):
        if i:
            lines.append(DisplayLine(LineKind.SPACE, ""))
        lines.append(DisplayLine(LineKind.DATE, format_date(entry.fecha, lang)))
        for group in group_entry(entry, lang):
            lines.append(DisplayLine(LineKind.GROUP, strings[f"news.group.{group.tipo.value}"]))
            for text in group.lines:
                first, *rest = wrap_lines(text, text_width, measure)
                lines.append(DisplayLine(LineKind.ITEM, first))
                lines.extend(DisplayLine(LineKind.CONTINUATION, r) for r in rest)
    return lines


def clamp_scroll(offset: int, total: int, visible: int) -> int:
    """El desplazamiento (en líneas) dentro de [0, máximo]; con todo a la vista, 0."""
    return max(0, min(offset, total - visible))
