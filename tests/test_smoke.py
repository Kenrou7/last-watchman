import asyncio

from game.app import run


def test_runs_300_frames_headless():
    state = asyncio.run(run(max_frames=300))
    assert state.frames == 300


def test_render_at_map_corner_does_not_crash():
    import pygame

    from game.render import Renderer
    from game.state import GameState

    pygame.init()
    try:
        screen = pygame.display.set_mode((1280, 720))
        state = GameState()
        r = Renderer()
        for move in [(-1, -1)] * 200 + [(1, 1)] * 400:
            state.update(0.1, move)
            r.draw(screen, state)
    finally:
        pygame.quit()
