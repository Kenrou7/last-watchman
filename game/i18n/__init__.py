"""Textos visibles del juego, uno por idioma (game/i18n/es.py, en.py).

Todo lo que se dibuja sale de `t(clave, **valores)`: los archivos de idioma son
diccionarios clave → formato (`str.format`, así los números y porcentajes se
formatean igual en todos los idiomas). Al importar se valida que todos los
idiomas tengan exactamente las mismas claves y los mismos `{campos}` en cada
una: un idioma incompleto falla al arrancar, no al mostrar el texto.

El idioma activo es global (lo leen todos los módulos de dibujado). Lo elige el
jugador en el menú y se guarda en el perfil (game/core/save.py); sin elección, sale
del navegador o del sistema (`detect_language`).
"""

import locale
import sys
from collections.abc import Iterable, Mapping
from string import Formatter
from typing import Any

from game.core.validation import DefinitionError, require
from game.i18n import en, es

Strings = Mapping[str, str]

LANGUAGES: dict[str, Strings] = {"es": es.STRINGS, "en": en.STRINGS}
FALLBACK = "en"  # el de la mayor parte del público si el del sistema no está


def fields_of(fmt: str) -> frozenset[str]:
    """Los `{campos}` de un formato ("Nivel {level}" → {"level"})."""
    return frozenset(name.split(".")[0] for _, name, _, _ in Formatter().parse(fmt) if name)


def validate(languages: Mapping[str, Strings]) -> None:
    """Mismas claves y mismos campos en todos los idiomas, contra el primero."""
    require(bool(languages), "idiomas", "no hay ninguno")
    (ref_code, ref), *others = languages.items()
    for code, strings in others:
        owner = f"idioma {code!r}"
        missing = sorted(set(ref) - set(strings))
        extra = sorted(set(strings) - set(ref))
        require(not missing, owner, f"faltan claves (que tiene {ref_code!r}): {missing}")
        require(not extra, owner, f"sobran claves (que {ref_code!r} no tiene): {extra}")
        for key, fmt in strings.items():
            require(
                fields_of(fmt) == fields_of(ref[key]),
                owner,
                f"{key!r} usa otros campos que en {ref_code!r}",
            )
    for code, strings in languages.items():
        for key, fmt in strings.items():
            require(bool(fmt.strip()), f"idioma {code!r}", f"{key!r} está vacía")


validate(LANGUAGES)

_current = FALLBACK


def language() -> str:
    return _current


def set_language(code: str) -> None:
    global _current  # noqa: PLW0603 - un solo idioma activo para todo el dibujado
    if code not in LANGUAGES:
        raise ValueError(f"idioma desconocido: {code!r}")
    _current = code


def next_language(code: str) -> str:
    """El idioma que sigue en el selector del menú (da la vuelta)."""
    codes = list(LANGUAGES)
    return codes[(codes.index(code) + 1) % len(codes)]


def t(key: str, **values: Any) -> str:
    """El texto de `key` en el idioma activo, con los valores formateados."""
    return LANGUAGES[_current][key].format(**values)


def has_key(key: str) -> bool:
    return key in LANGUAGES[FALLBACK]


def require_keys(owner: str, keys: Iterable[str]) -> None:
    """Para las definiciones: cada clave tiene que existir (en todos, ya validado)."""
    missing = sorted(k for k in keys if not has_key(k))
    require(not missing, owner, f"faltan textos: {missing}")


def require_formats(key: str, **values: Any) -> None:
    """`key` existe y su formato anda con estos valores en todos los idiomas."""
    require_keys("textos", (key,))
    for code, strings in LANGUAGES.items():
        try:
            strings[key].format(**values)
        except (KeyError, ValueError, IndexError) as e:
            raise DefinitionError(f"idioma {code!r}: {key!r} no formatea ({e})") from e


def match_language(tag: str | None) -> str:
    """ "es-AR", "en_US.UTF-8", "EN" → código soportado; si no, FALLBACK."""
    if not tag:
        return FALLBACK
    code = tag.replace("_", "-").split("-")[0].split(".")[0].lower()
    return code if code in LANGUAGES else FALLBACK


def detect_language() -> str:
    """El del navegador (`navigator.language`) en pygbag; el del sistema en desktop."""
    if sys.platform == "emscripten":
        import platform  # noqa: PLC0415  # en pygbag, `platform.window` es el window de JS

        return match_language(str(platform.window.navigator.language))  # type: ignore[attr-defined]
    return match_language(locale.getlocale()[0])
