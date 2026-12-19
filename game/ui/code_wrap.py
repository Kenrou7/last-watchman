"""Corte de un código largo (sin espacios) en líneas de `chars` letras. Sin pygame."""

ELLIPSIS = "..."


def wrap_code(code: str, chars: int, max_lines: int | None = None) -> list[str]:
    """Líneas de a lo sumo `chars` letras; con `max_lines`, la última termina en "..." si falta."""
    if chars < 1:
        raise ValueError(f"chars tiene que ser >= 1 (es {chars})")
    lines = [code[i : i + chars] for i in range(0, len(code), chars)]
    if max_lines is None or len(lines) <= max_lines:
        return lines
    kept = lines[:max_lines]
    kept[-1] = kept[-1][: max(0, chars - len(ELLIPSIS))] + ELLIPSIS
    return kept


def chars_per_line(text_width: int, sample: str, room: int) -> int:
    """Cuántas letras entran en `room` px si `sample` mide `text_width` px (con 5% de margen)."""
    if not sample or text_width <= 0:
        return 1
    return max(1, int(room * 0.95 * len(sample) / text_width))
