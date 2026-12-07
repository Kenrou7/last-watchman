"""Guardado persistente: formato, backends y guardados corruptos."""

import json
import logging
import sys
import types
from pathlib import Path

import pytest

from game.core import config
from game.core.save import (
    SAVE_VERSION,
    FileStorage,
    LocalStorage,
    MemoryStorage,
    SaveData,
    SaveStore,
    default_store,
)
from game.core.state import GameState


class FakeLocalStorage:
    """Imita window.localStorage (camelCase de JS): getItem da None si no existe la clave."""

    def __init__(self) -> None:
        self.items: dict[str, str] = {}

    def getItem(self, key: str) -> str | None:
        return self.items.get(key)

    def setItem(self, key: str, value: str) -> None:
        self.items[key] = value


def test_roundtrip_keeps_coins_and_levels():
    store = SaveStore(MemoryStorage())
    store.save(SaveData(coins=42, shop_levels={"damage": 2, "max_hp": 1}))
    assert store.load() == SaveData(coins=42, shop_levels={"damage": 2, "max_hp": 1})


def test_saved_json_has_version():
    storage = MemoryStorage()
    SaveStore(storage).save(SaveData(coins=3))
    assert storage.text is not None
    assert json.loads(storage.text)["version"] == SAVE_VERSION


def test_missing_save_starts_fresh():
    assert SaveStore(MemoryStorage()).load() == SaveData()


@pytest.mark.parametrize(
    "text",
    [
        "{not json",
        "[1, 2]",
        '{"version": 99, "coins": 5}',
        '{"coins": 5}',
        '{"version": 1, "coins": -3}',
        '{"version": 1, "coins": "mucho"}',
        '{"version": 1, "coins": true}',
        '{"version": 1, "coins": 5, "shop_levels": [1]}',
        '{"version": 1, "coins": 5, "shop_levels": {"damage": 1.5}}',
    ],
)
def test_corrupt_save_starts_fresh_and_logs(text, caplog):
    with caplog.at_level(logging.WARNING, logger="game.core.save"):
        data = SaveStore(MemoryStorage(text)).load()
    assert data == SaveData()
    assert "corrupto" in caplog.text


def test_game_starts_with_corrupt_save():
    s = GameState(seed=0, store=SaveStore(MemoryStorage("\x00basura")))
    assert s.total_coins == 0
    s.update(1 / 60)
    assert s.running


def test_file_storage_roundtrip(tmp_path: Path):
    path = tmp_path / "save.json"
    store = SaveStore(FileStorage(path))
    assert store.load() == SaveData()
    store.save(SaveData(coins=7, shop_levels={"pickup": 3}))
    assert SaveStore(FileStorage(path)).load() == SaveData(coins=7, shop_levels={"pickup": 3})


def test_local_storage_uses_single_key():
    ls = FakeLocalStorage()
    store = SaveStore(LocalStorage(ls, "clave"))
    assert store.load() == SaveData()
    store.save(SaveData(coins=1))
    assert list(ls.items) == ["clave"]
    assert SaveStore(LocalStorage(ls, "clave")).load().coins == 1


def test_default_store_uses_local_storage_in_browser(monkeypatch):
    ls = FakeLocalStorage()
    fake_platform = types.SimpleNamespace(window=types.SimpleNamespace(localStorage=ls))
    monkeypatch.setattr(sys, "platform", "emscripten")
    monkeypatch.setitem(sys.modules, "platform", fake_platform)
    default_store().save(SaveData(coins=9))
    assert json.loads(ls.items[config.SAVE_KEY])["coins"] == 9


def test_default_store_uses_file_on_desktop(monkeypatch, tmp_path: Path):
    monkeypatch.chdir(tmp_path)
    default_store().save(SaveData(coins=4))
    assert json.loads((tmp_path / config.SAVE_FILE).read_text(encoding="utf-8"))["coins"] == 4


def test_coins_persist_across_game_sessions():
    """Simula recargar la página: un GameState nuevo sobre el mismo almacenamiento."""
    storage = MemoryStorage()
    s = GameState(seed=0, store=SaveStore(storage))
    s.run_coins = 11
    s.player.hp = 0
    s.update(1 / 60)
    reloaded = GameState(seed=0, store=SaveStore(storage))
    assert reloaded.total_coins == 11
