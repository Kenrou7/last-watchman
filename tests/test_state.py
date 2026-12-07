import pytest

from game.core.state import GameState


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


def test_update_moves_player_and_camera_follows():
    state = GameState()
    x0, cx0 = state.player.x, state.camera.x
    state.update(0.1, (1, 0))
    assert state.player.x > x0
    assert state.camera.x - cx0 == pytest.approx(state.player.x - x0)


def test_huge_dt_is_capped():
    from game.core import config
    from game.entities import entity_config

    state = GameState()
    x0 = state.player.x
    state.update(5.0, (1, 0))
    assert state.player.x - x0 == pytest.approx(entity_config.PLAYER_SPEED * config.MAX_DT)
