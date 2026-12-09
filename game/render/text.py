"""Corte de texto en líneas, compartido por la intro, el libro y las tarjetas.

Nunca se achica la letra para que algo entre: si un texto no entra, se acorta
en game/i18n (los tests de tests/test_text_fit.py miden todos los textos).
"""

from collections.abc import Callable

import pygame


def wrap_lines(text: str, max_width: int, measure: Callable[[str], int]) -> list[str]:
    """Corta el texto en líneas que entren en `max_width` (según `measure`).

    "\\n" fuerza un corte. Una palabra sola más ancha que el máximo va en su línea.
    """
    lines: list[str] = []
    for paragraph in text.split("\n"):
        line = ""
        for word in paragraph.split():
            candidate = f"{line} {word}" if line else word
            if line and measure(candidate) > max_width:
                lines.append(line)
                line = word
            else:
                line = candidate
        lines.append(line)
    return lines


def wrap_text(font: pygame.font.Font, text: str, width: int) -> list[str]:
    """El texto cortado por palabras en líneas de hasta `width` px con esa fuente."""
    return wrap_lines(text, width, lambda s: font.size(s)[0])


def fits(font: pygame.font.Font, text: str, width: int) -> bool:
    """Si el texto entra entero en `width` px, en una sola línea."""
    return font.size(text)[0] <= width
