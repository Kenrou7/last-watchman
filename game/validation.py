"""Validación de definiciones de balance al cargar.

Las definiciones son `dataclass` frozen que llaman a estas funciones en su
`__post_init__`: un valor fuera de rango falla al importar el módulo (al
arrancar el juego) y no a mitad de partida. Una clave faltante o mal escrita ya
falla sola al construir la dataclass (TypeError de Python).
"""

from collections.abc import Container


class DefinitionError(ValueError):
    """Una definición de balance es inválida."""


def require(cond: bool, owner: str, message: str) -> None:
    """Falla con `owner: message` si `cond` es falsa."""
    if not cond:
        raise DefinitionError(f"{owner}: {message}")


def require_positive(owner: str, **values: float) -> None:
    for name, value in values.items():
        require(value > 0, owner, f"{name} debe ser > 0 (es {value})")


def require_non_negative(owner: str, **values: float) -> None:
    for name, value in values.items():
        require(value >= 0, owner, f"{name} debe ser >= 0 (es {value})")


def require_probability(owner: str, name: str, value: float) -> None:
    require(0.0 <= value <= 1.0, owner, f"{name} debe estar entre 0 y 1 (es {value})")


def require_known(owner: str, name: str, value: str, known: Container[str]) -> None:
    require(value in known, owner, f"{name} desconocido: {value!r}")
