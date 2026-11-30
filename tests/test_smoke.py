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


def test_render_enemy_attacks_does_not_crash():
    import pygame

    from game.render import Renderer
    from game.spawner import build_enemy
    from game.state import GameState
    from game.weapons import Projectile

    pygame.init()
    try:
        screen = pygame.display.set_mode((1280, 720))
        state = GameState(seed=0)
        p = state.player
        archer = build_enemy("archer", p.x - 300, p.y, 1.0)
        archer.windup = 0.3
        state.enemies = [archer]
        state.enemy_projectiles = [Projectile(p.x - 150, p.y, 230, 0, 10, 6, 750)]
        Renderer().draw(screen, state)
    finally:
        pygame.quit()
