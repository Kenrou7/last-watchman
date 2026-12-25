"""Agrupado de una salida para mostrarla: Nuevo, Mejoras, Arreglos y Mejoras internas.

Lógica pura. Los cambios menores no se listan uno por uno: se juntan en una sola línea
"Arreglos menores" al final del grupo de arreglos.
"""

from dataclasses import dataclass

from game import i18n
from game.news.news_defs import ChangeType, NewsEntry


@dataclass(frozen=True)
class NewsGroup:
    tipo: ChangeType
    lines: tuple[str, ...]


def group_entry(entry: NewsEntry, lang: str) -> tuple[NewsGroup, ...]:
    """Los grupos no vacíos de la salida, en el orden de `ChangeType`, con textos de `lang`."""
    lines: dict[ChangeType, list[str]] = {tipo: [] for tipo in ChangeType}
    has_minor = False
    for change in entry.cambios:
        if change.menor:
            has_minor = True
        else:
            lines[change.tipo].append(change.texto[lang])
    if has_minor:
        lines[ChangeType.ARREGLO].append(i18n.LANGUAGES[lang]["news.minor"])
    return tuple(NewsGroup(tipo, tuple(texts)) for tipo, texts in lines.items() if texts)
