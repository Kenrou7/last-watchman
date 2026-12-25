"""Novedades: grupos, líneas para mostrar (con corte de palabras) y recorrido de la lista."""

import datetime

import pytest

from game.news.news_defs import ChangeType, NewsChange, NewsEntry
from game.news.news_groups import group_entry
from game.news.news_lines import BULLET, LineKind, build_lines, clamp_scroll, format_date


def change(tipo: ChangeType, text: str, menor: bool = False) -> NewsChange:
    return NewsChange(tipo, {"es": f"{text} es", "en": f"{text} en"}, menor)


def entry(*changes: NewsChange, fecha: str = "2026-12-25") -> NewsEntry:
    return NewsEntry(datetime.date.fromisoformat(fecha), changes)


def chars(text: str) -> int:
    """Medida de prueba: un píxel por letra."""
    return len(text)


def test_groups_come_in_fixed_order_and_empty_ones_are_hidden() -> None:
    e = entry(
        change(ChangeType.INTERNO, "i"),
        change(ChangeType.ARREGLO, "a"),
        change(ChangeType.NUEVO, "n1"),
        change(ChangeType.NUEVO, "n2"),
    )
    groups = group_entry(e, "es")
    assert [g.tipo for g in groups] == [ChangeType.NUEVO, ChangeType.ARREGLO, ChangeType.INTERNO]
    assert groups[0].lines == ("n1 es", "n2 es")


def test_minor_changes_collapse_into_one_line_at_the_end_of_fixes() -> None:
    e = entry(
        change(ChangeType.ARREGLO, "a1"),
        change(ChangeType.NUEVO, "m1", menor=True),
        change(ChangeType.MEJORA, "m2", menor=True),
        change(ChangeType.ARREGLO, "m3", menor=True),
        change(ChangeType.ARREGLO, "a2"),
    )
    groups = {g.tipo: g.lines for g in group_entry(e, "es")}
    assert groups[ChangeType.ARREGLO] == ("a1 es", "a2 es", "Arreglos menores")
    assert ChangeType.NUEVO not in groups and ChangeType.MEJORA not in groups
    assert group_entry(e, "en")[0].lines[-1] == "Minor fixes"


def test_only_minor_changes_create_the_fixes_group() -> None:
    e = entry(change(ChangeType.NUEVO, "n"), change(ChangeType.INTERNO, "m", menor=True))
    groups = group_entry(e, "en")
    assert [(g.tipo, g.lines) for g in groups] == [
        (ChangeType.NUEVO, ("n en",)),
        (ChangeType.ARREGLO, ("Minor fixes",)),
    ]


def test_dates_are_localized() -> None:
    day = datetime.date(2026, 12, 25)
    assert format_date(day, "es") == "25 de diciembre de 2026"
    assert format_date(day, "en") == "December 25, 2026"


def test_lines_have_date_groups_and_items_with_spacing_between_entries() -> None:
    entries = [
        entry(change(ChangeType.NUEVO, "n"), fecha="2026-12-31"),
        entry(change(ChangeType.ARREGLO, "a")),
    ]
    lines = build_lines(entries, "en", 100, chars)
    assert [(ln.kind, ln.text) for ln in lines] == [
        (LineKind.DATE, "December 31, 2026"),
        (LineKind.GROUP, "New"),
        (LineKind.ITEM, "n en"),
        (LineKind.SPACE, ""),
        (LineKind.DATE, "December 25, 2026"),
        (LineKind.GROUP, "Fixes"),
        (LineKind.ITEM, "a en"),
    ]


def test_long_items_wrap_to_the_width_left_after_the_bullet() -> None:
    e = entry(change(ChangeType.NUEVO, "uno dos tres cuatro"))
    width = 12 + len(BULLET)
    lines = build_lines([e], "es", width, chars)
    assert [(ln.kind, ln.text) for ln in lines[2:]] == [
        (LineKind.ITEM, "uno dos tres"),
        (LineKind.CONTINUATION, "cuatro es"),
    ]


@pytest.mark.parametrize(
    ("offset", "total", "visible", "expected"),
    [(5, 30, 10, 5), (-3, 30, 10, 0), (99, 30, 10, 20), (4, 8, 10, 0), (0, 0, 10, 0)],
)
def test_scroll_is_clamped_between_zero_and_the_last_page(
    offset: int, total: int, visible: int, expected: int
) -> None:
    assert clamp_scroll(offset, total, visible) == expected
