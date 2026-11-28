import asyncio

from game.app import run


def test_runs_300_frames_headless():
    state = asyncio.run(run(max_frames=300))
    assert state.frames == 300
