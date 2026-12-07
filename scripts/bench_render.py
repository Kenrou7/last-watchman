"""Mide cuánto tarda en dibujarse un frame de partida con la pantalla llena.

Arma una escena fija (semilla 0): `MAX_ENEMIES` enemigos de todos los tipos
dentro de la vista, el jefe, gemas, monedas y proyectiles, y cronometra
`Renderer.draw` sin la lógica. Sirve para comparar cambios visuales (carta 16:
no empeorar más de un 20%).

    python scripts/bench_render.py            # 600 frames
    python scripts/bench_render.py --frames 2000
"""

from __future__ import annotations

import argparse
import logging
import os
import random
import statistics
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from game.combat.weapons import Projectile  # noqa: E402
from game.core import config  # noqa: E402 - después de ajustar sys.path
from game.core.state import GameState  # noqa: E402
from game.entities import entity_config
from game.entities.loot import Coin  # noqa: E402
from game.progression.xp import Gem  # noqa: E402
from game.ui.menu import Screen  # noqa: E402
from game.world.game_level import GameLevel  # noqa: E402
from game.world.spawner import build_enemy  # noqa: E402

log = logging.getLogger("bench_render")

KINDS = ("basic", "fast", "tank")
GEMS = 120
COINS = 60
PROJECTILES = 80


def build_scene(seed: int = 0) -> GameState:
    """Partida en curso con la vista llena de enemigos, botín y proyectiles."""
    state = GameState(seed=seed)
    state.screen = Screen.PLAYING
    rng = random.Random(seed)
    p = state.player
    p.max_hp = p.hp = 10**9  # que no muera durante la medición con --full
    state.camera.follow(p.x, p.y)
    cam = state.camera

    def spot() -> tuple[float, float]:
        return cam.x + rng.uniform(0, cam.view_w), cam.y + rng.uniform(0, cam.view_h)

    for i in range(entity_config.MAX_ENEMIES):
        x, y = spot()
        enemy = build_enemy(KINDS[i % len(KINDS)], x, y)
        enemy.flash = 0.05 if i % 10 == 0 else 0.0  # algunos con parpadeo de impacto
        state.enemies.append(enemy)
    state.game_level = GameLevel(500)  # divinidad: el jefe más cargado (alas, halo, rayo)
    boss = state.start_boss_fight().boss
    boss.x, boss.y = p.x + 200, p.y
    state.gems = [
        Gem(*spot(), value=1 + (i % 7 == 0) * 4, radius=entity_config.GEM_RADIUS)
        for i in range(GEMS)
    ]
    state.coins = [Coin(*spot(), value=1, radius=entity_config.COIN_RADIUS) for _ in range(COINS)]
    state.projectiles = [
        Projectile(*spot(), vx=300.0, vy=100.0, damage=1, radius=5, max_distance=900)
        for _ in range(PROJECTILES)
    ]
    return state


def measure(frames: int, full: bool = False) -> list[float]:
    """Milisegundos por frame de `Renderer.draw` (sin flip). Con `full`, también la lógica."""
    os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
    import pygame  # noqa: PLC0415 - después de fijar el driver de video

    from game.render.frame import Renderer  # noqa: PLC0415

    pygame.init()
    try:
        screen = pygame.display.set_mode((config.SCREEN_WIDTH, config.SCREEN_HEIGHT))
        state = build_scene()
        renderer = Renderer()
        for _ in range(30):  # calentamiento: cachés y primeras asignaciones
            renderer.draw(screen, state)
        times = []
        for i in range(frames):
            state.player.invulnerable_for = 0.2 if i % 40 < 10 else 0.0
            start = time.perf_counter()
            if full:  # subir de nivel ya no frena la lógica: las mejoras quedan pendientes
                state.update(1 / config.FPS)
            renderer.draw(screen, state)
            times.append((time.perf_counter() - start) * 1000)
        return times
    finally:
        pygame.quit()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--frames", type=int, default=600)
    parser.add_argument("--full", action="store_true", help="medir también state.update")
    args = parser.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    times = sorted(measure(args.frames, args.full))
    p95 = times[int(len(times) * 0.95) - 1]
    log.info(
        "%s · %d frames · mediana %.2f ms · media %.2f ms · p95 %.2f ms",
        "lógica + dibujado" if args.full else "dibujado",
        len(times),
        statistics.median(times),
        statistics.fmean(times),
        p95,
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
