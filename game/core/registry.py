"""Registros: cada feature se agrega desde su propio módulo, sin tocar un archivo central.

Un `Registry` guarda valores por clave. Con `package`, la primera lectura importa
todos los módulos de ese paquete: cada uno se registra al importarse. Así, sumar una
pantalla, una opción de menú o una capa de dibujado es agregar un archivo al paquete
(ver docs/arquitectura.md).
"""

import importlib
import pkgutil
from collections.abc import Hashable, Iterator
from typing import Generic, TypeVar

K = TypeVar("K", bound=Hashable)
V = TypeVar("V")


def load_modules(package: str) -> None:
    """Importa todos los módulos de `package` (no recursivo)."""
    pkg = importlib.import_module(package)
    for info in sorted(pkgutil.iter_modules(pkg.__path__), key=lambda i: i.name):
        importlib.import_module(f"{package}.{info.name}")


class Registry(Generic[K, V]):  # noqa: UP046 - target py311: sin sintaxis de genéricos PEP 695
    def __init__(self, what: str, package: str | None = None) -> None:
        self.what = what  # para los errores: "pantalla", "opción del menú de pausa"…
        self._package = package
        self._loaded = package is None
        self._items: dict[K, V] = {}

    def register(self, key: K, value: V) -> None:
        if key in self._items:
            raise ValueError(f"{self.what} registrada dos veces: {key}")
        self._items[key] = value

    def unregister(self, key: K) -> None:
        """Saca una clave registrada (tests que agregan una de prueba)."""
        del self._items[key]

    def get(self, key: K) -> V:
        self._load()
        if key not in self._items:
            raise KeyError(f"{self.what} sin registrar: {key}")
        return self._items[key]

    def __contains__(self, key: object) -> bool:
        self._load()
        return key in self._items

    def values(self) -> Iterator[V]:
        self._load()
        return iter(list(self._items.values()))

    def _load(self) -> None:
        if not self._loaded and self._package is not None:
            self._loaded = True  # antes de importar: los módulos registran durante la carga
            load_modules(self._package)
