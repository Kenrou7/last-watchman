"""Dónde se guarda el texto del guardado: localStorage del navegador, un archivo o memoria."""

from pathlib import Path
from typing import Any, Protocol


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
