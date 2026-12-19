"""Código de guardado: el guardado entero como un texto para pasarlo a otro navegador.

Formato: `LW1:` + base64 url-safe de zlib(JSON del guardado). El JSON es el mismo que
guarda `save.dump`, y al importar se valida con `save.parse` (igual que un guardado
cargado). Lógica pura: copiar y pegar está en game/core/clipboard.py.
"""

import base64
import binascii
import zlib

from game.core import save
from game.core.save import SaveData
from game.core.save_migrations import CorruptSave

PREFIX = "LW1:"  # versión del formato del código (no del guardado, que lleva la suya)
MAX_JSON_BYTES = 1_000_000  # tope al descomprimir: un código trucho no puede llenar la memoria


class InvalidSaveCode(Exception):
    """El texto pegado no es un código de guardado válido."""


def export_code(data: SaveData) -> str:
    packed = zlib.compress(save.dump(data).encode("utf-8"), level=9)
    return PREFIX + base64.urlsafe_b64encode(packed).decode("ascii")


def import_code(code: str) -> SaveData:
    """Código → SaveData. Cualquier problema es `InvalidSaveCode` (con la causa encadenada)."""
    # Un código pegado puede venir cortado en líneas o con espacios: se ignoran.
    text = "".join(code.split())
    if not text.startswith(PREFIX):
        raise InvalidSaveCode(f"el código no empieza con {PREFIX}")
    try:
        packed = base64.b64decode(_padded(text[len(PREFIX) :]), altchars=b"-_", validate=True)
        # Con tope, `decompress` corta al llegar a MAX: un guardado real pesa unos KB.
        raw = zlib.decompressobj().decompress(packed, MAX_JSON_BYTES)
        if len(raw) >= MAX_JSON_BYTES:
            raise InvalidSaveCode("el código descomprimido es demasiado grande")
        return save.parse(raw.decode("utf-8"))
    except InvalidSaveCode:
        raise
    except (binascii.Error, ValueError, zlib.error, CorruptSave) as e:
        # ValueError cubre UnicodeError (utf-8) y los textos no ASCII en base64.
        raise InvalidSaveCode(f"código inválido: {e}") from e


def _padded(b64: str) -> str:
    """Restituye el relleno `=` por si el código llegó sin él."""
    return b64 + "=" * (-len(b64) % 4)
