import asyncio

from game.core.app import run


def test_runs_300_frames_headless():
    state = asyncio.run(run(max_frames=300))
    assert state.frames == 300


def test_render_at_map_corner_does_not_crash():
    import pygame

    from game.core.state import GameState
    from game.render.frame import Renderer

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

    from game.combat.weapons import Projectile
    from game.core.state import GameState
    from game.render.frame import Renderer
    from game.world.spawner import build_enemy

    pygame.init()
    try:
        screen = pygame.display.set_mode((1280, 720))
        state = GameState(seed=0)
        p = state.player
        archer = build_enemy("archer", p.x - 300, p.y)
        archer.windup = 0.3
        state.enemies = [archer]
        state.enemy_projectiles = [Projectile(p.x - 150, p.y, 230, 0, 10, 6, 750)]
        Renderer().draw(screen, state)
    finally:
        pygame.quit()


def test_render_elites_and_blasts_does_not_crash():
    import pygame

    from game.core.state import GameState
    from game.entities.affix_defs import AFFIX_DEFS
    from game.entities.elites import Blast, make_elite
    from game.render.frame import Renderer
    from game.world.spawner import build_enemy

    pygame.init()
    try:
        screen = pygame.display.set_mode((1280, 720))
        state = GameState(seed=0)
        p = state.player
        elite = build_enemy("tank", p.x - 200, p.y)
        make_elite(elite, tuple(AFFIX_DEFS)[:3], float("inf"))
        state.enemies = [elite]
        state.horde.blasts = [
            Blast(p.x + 100, p.y, 90, 10, fuse=0.5, flash=0.2),
            Blast(p.x - 100, p.y, 90, 10, fuse=0.0, flash=0.2),
        ]
        Renderer().draw(screen, state)
    finally:
        pygame.quit()
