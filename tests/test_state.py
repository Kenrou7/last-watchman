import pytest

from game.state import GameState


def test_update_accumulates_time_and_frames():
    state = GameState()
    for _ in range(10):
        state.update(0.1)
    assert state.frames == 10
    assert state.elapsed == pytest.approx(1.0)


def test_negative_dt_fails_fast():
    with pytest.raises(ValueError):
        GameState().update(-0.01)


def test_quit_stops_running():
    state = GameState()
    state.quit()
    assert state.running is False
