"""Mide la dificultad haciendo jugar a un bot, sin pantalla.

Uso (ver README → "Simulación de dificultad"):

    python scripts/simulate.py --profile habil --seeds 10
    python scripts/simulate.py --profile quieto --seeds 10 --max-level 6
    python scripts/simulate.py --profile habil --seeds 10 --jobs 5
    python scripts/simulate.py --watch --profile habil --seed 3   # ver jugar al bot (ventana)

Imprime por semilla el nivel de juego alcanzado (y tiempo, nivel de jugador y
kills), la mediana y si se cumplen los objetivos de game/sim/sim_defs.py. Semillas 0..N-1 y dt fijo:
la misma corrida da siempre el mismo resultado.

Con `--watch` abre la ventana y se ve jugar al bot de una semilla (solo escritorio):
teclas 1/2/4/8 velocidad, espacio pausa, N un paso, H panel, R reiniciar, Esc salir.
"""

from __future__ import annotations

import argparse
import os
import sys
from concurrent.futures import ProcessPoolExecutor
from functools import partial

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from game.sim.bot import PROFILES  # noqa: E402 - después de ajustar sys.path
from game.sim.sim_defs import SIM_MAX_TIME, TARGETS  # noqa: E402
from game.sim.simulation import (  # noqa: E402
    RunResult,
    check_idle,
    check_skilled,
    median_level,
    run_bot,
)


def fmt_time(seconds: float) -> str:
    m, s = divmod(int(seconds), 60)
    return f"{m:2d}:{s:02d}"


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--profile", choices=sorted(PROFILES), default="habil")
    parser.add_argument("--seeds", type=int, default=10, help="cantidad de semillas (0..N-1)")
    parser.add_argument(
        "--max-level",
        type=int,
        default=TARGETS.skilled_never,
        help="la partida termina al llegar a este nivel de juego",
    )
    parser.add_argument(
        "--minutes",
        type=float,
        default=SIM_MAX_TIME / 60,
        help="tope de seguridad de cada partida",
    )
    parser.add_argument(
        "--jobs", type=int, default=1, help="procesos en paralelo (no cambia los resultados)"
    )
    parser.add_argument(
        "--watch", action="store_true", help="abre la ventana y muestra jugar al bot (escritorio)"
    )
    parser.add_argument("--seed", type=int, default=0, help="semilla de --watch (por defecto 0)")
    args = parser.parse_args(argv)
    if args.seed < 0:
        parser.error("--seed debe ser >= 0")
    if args.seeds < 1 or args.jobs < 1 or args.max_level < 2 or args.minutes <= 0:
        parser.error("--seeds y --jobs deben ser >= 1, --max-level >= 2 y --minutes > 0")
    return args


def report(profile: str, results: list[RunResult], max_level: int) -> list[str]:
    """Imprime la tabla y devuelve los objetivos incumplidos."""
    print(f"perfil {profile} · tope nivel de juego {max_level}")
    print("semilla  nv.juego  tiempo  nv.jugador  kills  murió")
    for r in results:
        died = "sí" if r.died else "no"
        print(
            f"{r.seed:7d}  {r.game_level:8d}  {fmt_time(r.time)}  {r.level:10d}  "
            f"{r.kills:5d}  {died}"
        )
    print(f"mediana  {median_level(results):8g}")
    if profile == "quieto":
        return check_idle(results, TARGETS)
    if max_level < TARGETS.skilled_never:
        print(
            f"(con tope nivel {max_level} no se puede verificar 'ninguna llega al nivel "
            f"{TARGETS.skilled_never}')"
        )
    return check_skilled(results, TARGETS)


def run_seed(profile: str, max_level: int, max_time: float, seed: int) -> RunResult:
    """Una partida con un bot nuevo (función de módulo: se puede mandar a otro proceso)."""
    return run_bot(PROFILES[profile](), seed, max_level, max_time)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    if args.watch:
        from game.sim.watch_view import run_watch  # noqa: PLC0415 - pygame solo en este modo

        run_watch(args.profile, args.seed, args.max_level, args.minutes * 60)
        return 0
    run = partial(run_seed, args.profile, args.max_level, args.minutes * 60)
    seeds = range(args.seeds)
    if args.jobs == 1:
        results = [run(seed) for seed in seeds]
    else:
        with ProcessPoolExecutor(args.jobs) as pool:
            results = list(pool.map(run, seeds))
    fails = report(args.profile, results, args.max_level)
    for f in fails:
        print(f"✗ objetivo: {f}")
    if not fails:
        print("✓ cumple los objetivos")
    return 0


if __name__ == "__main__":
    sys.exit(main())
