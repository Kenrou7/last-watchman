"""Monedas en el HUD: total guardado más lo ganado en la partida, y que el total persiste."""

from pathlib import Path

import pytest

from game.core.save import SaveData, SaveStore
from game.core.state import GameState
from game.core.storage import FileStorage, MemoryStorage, Storage
from game.render.hud import hud_texts


def state_with(storage: Storage, saved: int) -> GameState:
    SaveStore(storage).save(SaveData(coins=saved))
    s = GameState(seed=0, store=SaveStore(storage))
    s.restart()
    return s


def die(s: GameState) -> None:
    s.player.hp = 0
    s.update(1 / 60)


def test_hud_shows_saved_total_and_coins_of_the_run():
    s = state_with(MemoryStorage(), saved=140)
    assert hud_texts(s)["coins"] == "140 (+0)"
    s.run_coins = 12
    assert hud_texts(s)["coins"] == "152 (+12)"


def test_hud_total_does_not_double_count_deposited_coins():
    """Al abrir la tienda en la pausa se depositan: el total no cambia por eso."""
    s = state_with(MemoryStorage(), saved=140)
    s.run_coins = 12
    s._deposit_run_coins()
    assert hud_texts(s)["coins"] == "152 (+12)"


def test_hud_abbreviates_large_totals():
    s = state_with(MemoryStorage(), saved=2_500_000)
    assert hud_texts(s)["coins"] == "2.5M (+0)"


def test_hud_total_matches_the_game_over_total():
    s = state_with(MemoryStorage(), saved=140)
    s.run_coins = 12
    before = hud_texts(s)["coins"]
    die(s)
    assert s.summary()["coins"] == 12
    assert s.total_coins == 152
    assert before == f"{s.total_coins} (+{s.summary()['coins']})"


@pytest.fixture(params=["memory", "file"])
def storage(request: pytest.FixtureRequest, tmp_path: Path) -> Storage:
    return MemoryStorage() if request.param == "memory" else FileStorage(tmp_path / "save.json")


def test_total_persists_after_dying_and_starting_again(storage: Storage):
    s = state_with(storage, saved=140)
    s.run_coins = 12
    die(s)
    again = GameState(seed=0, store=SaveStore(storage))
    again.restart()
    assert again.total_coins == 152
    assert hud_texts(again)["coins"] == "152 (+0)"


def test_total_persists_after_abandoning_and_starting_again(storage: Storage):
    s = state_with(storage, saved=140)
    s.run_coins = 12
    s.abandon_run()
    s.restart()
    assert hud_texts(s)["coins"] == "152 (+0)"
    again = GameState(seed=0, store=SaveStore(storage))
    assert again.total_coins == 152
