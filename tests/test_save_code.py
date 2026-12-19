"""Código de guardado: exportar e importar el guardado como texto."""

import base64
import json
import zlib

import pytest

from game.audio.settings import AudioSettings
from game.core import save_code
from game.core.save import SaveData
from game.core.save_code import InvalidSaveCode, export_code, import_code
from game.progression.progress import Checkpoint, RunProgress
from game.tutorial.tutorial import TutorialProgress


def rich_save() -> SaveData:
    return SaveData(
        coins=1234,
        shop_levels={"max_hp": 2, "damage": 1},
        checkpoint=Checkpoint(boss_level=10),
        progress=RunProgress(player_level=3, xp=1, upgrades={"damage": 2}),
        audio=AudioSettings(volume=0.5, muted=True),
        language="en",
        intro_seen=True,
        book=(10, 20),
        best_level=25,
        completed=True,
        tutorial=TutorialProgress(seen=("you",), skipped=True),
    )


def pack(payload: bytes, prefix: str = save_code.PREFIX) -> str:
    return prefix + base64.urlsafe_b64encode(payload).decode("ascii")


def test_roundtrip_keeps_everything():
    data = rich_save()
    assert import_code(export_code(data)) == data


def test_default_save_roundtrips():
    assert import_code(export_code(SaveData())) == SaveData()


def test_code_is_ascii_without_whitespace_and_has_prefix():
    code = export_code(rich_save())
    assert code.isascii()
    assert code == "".join(code.split())
    assert code.startswith(save_code.PREFIX)


def test_code_with_spaces_and_line_breaks_still_imports():
    code = export_code(rich_save())
    wrapped = "\n".join(code[i : i + 20] for i in range(0, len(code), 20))
    assert import_code("  " + wrapped.replace("\n", " \r\n ") + "\n") == rich_save()


def test_code_without_padding_still_imports():
    code = export_code(rich_save())
    assert import_code(code.rstrip("=")) == rich_save()


def json_code(payload: object) -> str:
    return pack(zlib.compress(json.dumps(payload).encode("utf-8")))


@pytest.mark.parametrize(
    "code",
    [
        "",
        "   \n",
        "hola mundo",
        "LW1:",
        "LW1:!!!no es base64!!!",
        "LW1:ñandú",
        pack(b"esto no es zlib"),  # base64 válido, pero no zlib
        pack(zlib.compress(b"no es json")),
        pack(zlib.compress(b"\xff\xfe")),  # no es utf-8
        pack(zlib.compress(b"[1, 2]")),  # JSON que no es un objeto
        json_code({"version": 1, "coins": -5}),
        pack(zlib.compress(b"{}"), prefix="LW9:"),  # prefijo de otra versión
    ],
)
def test_invalid_codes_raise(code):
    with pytest.raises(InvalidSaveCode):
        import_code(code)


def test_valid_code_with_wrong_prefix_is_rejected():
    code = export_code(rich_save())
    with pytest.raises(InvalidSaveCode):
        import_code(code.removeprefix(save_code.PREFIX))


def test_decompression_bomb_is_rejected(monkeypatch):
    monkeypatch.setattr(save_code, "MAX_JSON_BYTES", 100)
    big = zlib.compress(b'{"coins": 0, "pad": "' + b"a" * 10_000 + b'"}', level=9)
    with pytest.raises(InvalidSaveCode, match="grande"):
        import_code(pack(big))


def test_original_error_is_chained():
    with pytest.raises(InvalidSaveCode) as info:
        import_code(pack(b"esto no es zlib"))
    assert isinstance(info.value.__cause__, zlib.error)
