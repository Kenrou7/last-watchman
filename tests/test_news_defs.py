"""Novedades: el archivo se valida al cargar y un error avisa dónde está."""

import copy
import datetime
from typing import Any

import pytest

from game.core.validation import DefinitionError
from game.news import news_defs
from game.news.news_defs import ChangeType, parse_news


def change(**fields: Any) -> dict[str, Any]:
    return {"tipo": "nuevo", "texto": {"es": "Hola", "en": "Hello"}, **fields}


def entry(fecha: str = "2026-12-25", *changes: dict[str, Any]) -> dict[str, Any]:
    return {"fecha": fecha, "cambios": list(changes) or [change()]}


def test_valid_news_parse_with_defaults() -> None:
    news = parse_news([entry("2026-12-31", change(id="45", menor=True)), entry()])
    assert [e.fecha for e in news] == [datetime.date(2026, 12, 31), datetime.date(2026, 12, 25)]
    first = news[0].cambios[0]
    assert first.tipo is ChangeType.NUEVO and first.menor is True and first.id == "45"
    plain = news[1].cambios[0]
    assert plain.menor is False and plain.id is None
    assert plain.texto == {"es": "Hola", "en": "Hello"}


def test_empty_list_is_allowed_and_has_no_latest_date(monkeypatch: pytest.MonkeyPatch) -> None:
    assert parse_news([]) == ()
    monkeypatch.setattr(news_defs, "NEWS", ())
    assert news_defs.latest_news_date() == ""


def test_shipped_news_file_loads_and_is_in_every_language() -> None:
    news = news_defs.load_news()
    assert news and news_defs.latest_news_date() == news[0].fecha.isoformat()
    assert all(c.texto["es"] and c.texto["en"] for e in news for c in e.cambios)


@pytest.mark.parametrize(
    ("raw", "message"),
    [
        ([entry("2026-12-25", change(tipo="otro"))], "tipo desconocido: 'otro'"),
        ([entry("2026-12-25", change(texto={"es": "Hola"}))], "texto.en"),
        ([entry("2026-12-25", change(texto={"es": "Hola", "en": "  "}))], "texto.en"),
        ([entry("2026-12-25", {"tipo": "nuevo"})], "falta texto"),
        ([entry("2026-12-25", change(menor="si"))], "menor"),
        ([entry("2026-12-25", change(id=45))], "id"),
        ([entry("2026-13-01")], "fecha inválida"),
        ([entry("31/12/2026")], "fecha inválida"),
        ([entry("2026-1-5")], "AAAA-MM-DD"),
        ([{"cambios": [change()]}], "fecha"),
        ([entry("2026-12-25"), entry("2026-12-31")], "más nueva a la más vieja"),
        ([entry("2026-12-25"), entry("2026-12-25")], "sin repetir fecha"),
        ([{"fecha": "2026-12-25", "cambios": []}], "cambios no puede estar vacío"),
        ([{"fecha": "2026-12-25"}], "cambios no puede estar vacío"),
        ({"fecha": "2026-12-25"}, "lista"),
    ],
)
def test_invalid_news_fail_with_a_clear_message(raw: object, message: str) -> None:
    with pytest.raises(DefinitionError, match=message):
        parse_news(copy.deepcopy(raw))


def test_error_names_the_entry_and_the_change() -> None:
    raw = [entry("2026-12-31"), entry("2026-12-25", change(), change(tipo="otro"))]
    with pytest.raises(DefinitionError, match=r"novedades\[1\] \(2026-12-25\)\.cambios\[1\]"):
        parse_news(raw)
