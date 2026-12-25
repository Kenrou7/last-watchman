"""Novedades: qué cambió en cada salida, leídas de news.json y validadas al cargar.

El archivo es una lista de salidas, la más nueva primero. Un error se avisa con el
nombre de la salida y del campo, y falla al importar (al arrancar), no al abrir la
pantalla. El archivo vive en el paquete para que también viaje en el build web.
"""

import datetime
import json
from collections.abc import Mapping
from dataclasses import dataclass
from enum import StrEnum
from pathlib import Path
from typing import Any

from game.core.validation import DefinitionError, require
from game.i18n import LANGUAGES

NEWS_FILE = Path(__file__).with_name("news.json")


class ChangeType(StrEnum):
    """Tipo de cambio; el orden es el de los grupos en pantalla."""

    NUEVO = "nuevo"
    MEJORA = "mejora"
    ARREGLO = "arreglo"
    INTERNO = "interno"


@dataclass(frozen=True)
class NewsChange:
    tipo: ChangeType
    texto: Mapping[str, str]  # idioma → texto
    menor: bool = False  # los menores no se listan: se juntan en "Arreglos menores"
    id: str | None = None  # número de carta, nunca se muestra


@dataclass(frozen=True)
class NewsEntry:
    fecha: datetime.date
    cambios: tuple[NewsChange, ...]


def _parse_change(raw: object, owner: str) -> NewsChange:
    if not isinstance(raw, dict):
        raise DefinitionError(f"{owner}: tiene que ser un objeto")
    tipo = raw.get("tipo")
    known = [t.value for t in ChangeType]
    require(tipo in known, owner, f"tipo desconocido: {tipo!r} (valores: {known})")
    menor = raw.get("menor", False)
    require(isinstance(menor, bool), owner, f"menor debe ser true o false (es {menor!r})")
    ident = raw.get("id")
    require(ident is None or isinstance(ident, str), owner, f"id debe ser un texto (es {ident!r})")
    texto = raw.get("texto")
    if not isinstance(texto, dict):
        raise DefinitionError(f"{owner}: falta texto (un objeto con un texto por idioma)")
    for lang in LANGUAGES:
        value = texto.get(lang)
        require(
            isinstance(value, str) and bool(value.strip()),
            owner,
            f"texto.{lang} falta o está vacío",
        )
    return NewsChange(
        tipo=ChangeType(str(tipo)),
        texto={lang: str(v) for lang, v in texto.items()},
        menor=menor,
        id=ident,
    )


def _parse_date(raw: object, owner: str) -> datetime.date:
    if not isinstance(raw, str):
        raise DefinitionError(f"{owner}: fecha debe ser un texto AAAA-MM-DD (es {raw!r})")
    try:
        date = datetime.date.fromisoformat(raw)
    except ValueError as e:
        raise DefinitionError(f"{owner}: fecha inválida {raw!r} (se espera AAAA-MM-DD): {e}") from e
    require(date.isoformat() == raw, owner, f"fecha {raw!r} no está en formato AAAA-MM-DD")
    return date


def parse_news(raw: Any) -> tuple[NewsEntry, ...]:
    """Lista cruda (del JSON) → salidas validadas, la más nueva primero."""
    if not isinstance(raw, list):
        raise DefinitionError("novedades: tiene que ser una lista de salidas")
    entries: list[NewsEntry] = []
    for i, item in enumerate(raw):
        owner = f"novedades[{i}]"
        if not isinstance(item, dict):
            raise DefinitionError(f"{owner}: tiene que ser un objeto")
        date = _parse_date(item.get("fecha"), owner)
        owner = f"novedades[{i}] ({date.isoformat()})"
        changes = item.get("cambios")
        if not isinstance(changes, list) or not changes:
            raise DefinitionError(f"{owner}: cambios no puede estar vacío")
        if entries:
            require(
                date < entries[-1].fecha,
                owner,
                "las salidas van de la más nueva a la más vieja, sin repetir fecha "
                f"(antes va {entries[-1].fecha.isoformat()})",
            )
        parsed = tuple(_parse_change(c, f"{owner}.cambios[{j}]") for j, c in enumerate(changes))
        entries.append(NewsEntry(date, parsed))
    return tuple(entries)


def load_news(path: Path = NEWS_FILE) -> tuple[NewsEntry, ...]:
    return parse_news(json.loads(path.read_text(encoding="utf-8")))


NEWS: tuple[NewsEntry, ...] = load_news()


def latest_news_date() -> str:
    """Fecha ISO de la salida más nueva; "" si no hay novedades. Lee `NEWS` en cada uso."""
    return NEWS[0].fecha.isoformat() if NEWS else ""
