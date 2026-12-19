"""Dónde se guarda el texto del guardado: localStorage del navegador, un archivo o memoria."""

import logging
from collections.abc import Iterable
from pathlib import Path
from typing import Any, Protocol

log = logging.getLogger(__name__)


class Storage(Protocol):
    """Backend de texto: devuelve None si todavía no hay nada guardado."""

    def read(self) -> str | None: ...

    def write(self, text: str) -> None: ...


class MemoryStorage:
    def __init__(self, text: str | None = None) -> None:
        self.text = text

    def read(self) -> str | None:
        return self.text

    def write(self, text: str) -> None:
        self.text = text


class FileStorage:
    def __init__(self, path: Path) -> None:
        self.path = path

    def read(self) -> str | None:
        return self.path.read_text(encoding="utf-8") if self.path.exists() else None

    def write(self, text: str) -> None:
        self.path.write_text(text, encoding="utf-8")


class LocalStorage:
    """`window.localStorage` del navegador (pygbag), con una sola clave."""

    def __init__(self, local_storage: Any, key: str) -> None:
        self.local_storage = local_storage
        self.key = key

    def read(self) -> str | None:
        value = self.local_storage.getItem(self.key)
        return None if value is None else str(value)

    def write(self, text: str) -> None:
        self.local_storage.setItem(self.key, text)


def migrate_keys(local_storage: Any, legacy_keys: Iterable[str], key: str) -> None:
    """Mueve el guardado de las claves viejas de localStorage a `key` y las borra.

    Si `key` ya existe gana: la vieja solo se borra (así no queda basura ni se pisa
    un guardado más nuevo). Es idempotente: sin claves viejas no hace nada.
    """
    for old in legacy_keys:
        value = local_storage.getItem(old)
        if value is None:
            continue
        if local_storage.getItem(key) is None:
            local_storage.setItem(key, value)
            log.info("Guardado migrado de la clave %r a %r", old, key)
        else:
            log.info("Ya existe %r: se descarta la clave vieja %r", key, old)
        local_storage.removeItem(old)
