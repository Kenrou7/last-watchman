"""Guardado persistente entre partidas: monedas y mejoras permanentes.

`SaveStore` expone una interfaz única (`load()` / `save(data)`) sobre un
backend de texto: `localStorage` del navegador en pygbag, un archivo JSON en
desktop y uno en memoria para los tests. El JSON lleva `version` para poder
migrarlo más adelante.

Un guardado corrupto es el único error que se tolera (CLAUDE.md): se loguea y
se arranca con uno nuevo, sin romper el juego.
"""

import json
import logging
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Protocol

from game import config

log = logging.getLogger(__name__)

SAVE_VERSION = 1


@dataclass
class SaveData:
    coins: int = 0
    shop_levels: dict[str, int] = field(default_factory=dict)
    version: int = SAVE_VERSION


class CorruptSave(ValueError):
    """El texto guardado no es un guardado válido."""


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


def _non_negative_int(value: object, name: str) -> int:
    if not isinstance(value, int) or isinstance(value, bool) or value < 0:
        raise CorruptSave(f"{name} debe ser un entero >= 0 (es {value!r})")
    return value


def parse(text: str) -> SaveData:
    """Texto JSON → SaveData. Falla con CorruptSave si algo no cierra."""
    try:
        raw = json.loads(text)
    except json.JSONDecodeError as e:
        raise CorruptSave(f"JSON inválido: {e}") from e
    if not isinstance(raw, dict):
        raise CorruptSave("el guardado no es un objeto JSON")
    if raw.get("version") != SAVE_VERSION:
        raise CorruptSave(f"versión desconocida: {raw.get('version')!r}")
    levels = raw.get("shop_levels", {})
    if not isinstance(levels, dict):
        raise CorruptSave("shop_levels no es un objeto")
    return SaveData(
        coins=_non_negative_int(raw.get("coins", 0), "coins"),
        shop_levels={str(k): _non_negative_int(v, f"shop_levels.{k}") for k, v in levels.items()},
    )


def dump(data: SaveData) -> str:
    return json.dumps(
        {"version": data.version, "coins": data.coins, "shop_levels": data.shop_levels},
        sort_keys=True,
    )


class SaveStore:
    def __init__(self, storage: Storage) -> None:
        self.storage = storage

    def load(self) -> SaveData:
        """El guardado actual; uno nuevo si no existe o está corrupto."""
        text = self.storage.read()
        if text is None:
            log.info("No hay guardado: se crea uno nuevo")
            return SaveData()
        try:
            return parse(text)
        except CorruptSave as e:
            log.warning("Guardado corrupto (%s): se crea uno nuevo", e)
            return SaveData()

    def save(self, data: SaveData) -> None:
        self.storage.write(dump(data))


def default_store() -> SaveStore:
    """localStorage en el navegador; archivo JSON local en desktop."""
    if sys.platform == "emscripten":
        import platform  # noqa: PLC0415  # en pygbag, `platform.window` es el window de JS

        window = platform.window  # type: ignore[attr-defined]  # lo agrega pygbag
        return SaveStore(LocalStorage(window.localStorage, config.SAVE_KEY))
    return SaveStore(FileStorage(Path(config.SAVE_FILE)))
