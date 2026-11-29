"""Mide la dificultad haciendo jugar a un bot, sin pantalla.

Uso (ver README → "Simulación de dificultad"):

    python scripts/simulate.py --profile habil --seeds 10 --minutes 15
    python scripts/simulate.py --profile quieto --seeds 10 --minutes 3
    python scripts/simulate.py --profile habil --seeds 10 --minutes 20 --jobs 5

Imprime por semilla el tiempo sobrevivido, el nivel y los kills, la mediana y si
se cumplen los objetivos de game/sim_defs.py. Semillas 0..N-1 y dt fijo:
la misma corrida da siempre el mismo resultado.
"""

from __future__ import annotations

import argparse
import os
import sys
from concurrent.futures import ProcessPoolExecutor
from functools import partial

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from game.bot import PROFILES  # noqa: E402 - después de ajustar sys.path
from game.sim_defs import TARGETS  # noqa: E402
from game.simulation import (  # noqa: E402
    RunResult,
    check_idle,
    check_skilled,
    median_time,
    run_bot,
)


def fmt_time(seconds: float) -> str:
    m, s = divmod(int(seconds), 60)
    return f"{m:2d}:{s:02d}"


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--profile", choices=sorted(PROFILES), default="habil")
    parser.add_argument("--seeds", type=int, default=10, help="cantidad de semillas (0..N-1)")
    parser.add_argument("--minutes", type=float, default=15.0, help="tope de cada partida")
    parser.add_argument(
        "--jobs", type=int, default=1, help="procesos en paralelo (no cambia los resultados)"
    )
    args = parser.parse_args(argv)
    if args.seeds < 1 or args.minutes <= 0 or args.jobs < 1:
        parser.error("--seeds y --jobs deben ser >= 1 y --minutes > 0")
    return args


def report(profile: str, results: list[RunResult], max_time: float) -> list[str]:
    """Imprime la tabla y devuelve los objetivos incumplidos."""
    print(f"perfil {profile} · tope {fmt_time(max_time)}")
    print("semilla  tiempo  nivel  kills  murió")
    for r in results:
        died = "sí" if r.died else "no"
        print(f"{r.seed:7d}  {fmt_time(r.time)}  {r.level:5d}  {r.kills:5d}  {died}")
    print(f"mediana  {fmt_time(median_time(results))}")
    if profile == "quieto":
        return check_idle(results, TARGETS)
    if max_time < TARGETS.skilled_never:
        print(
            f"(con tope {fmt_time(max_time)} no se puede verificar 'ninguna llega a "
            f"{fmt_time(TARGETS.skilled_never)}')"
        )
    return check_skilled(results, TARGETS)


def run_seed(profile: str, max_time: float, seed: int) -> RunResult:
    """Una partida con un bot nuevo (función de módulo: se puede mandar a otro proceso)."""
    return run_bot(PROFILES[profile](), seed, max_time)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    max_time = args.minutes * 60
    run = partial(run_seed, args.profile, max_time)
    seeds = range(args.seeds)
    if args.jobs == 1:
        results = [run(seed) for seed in seeds]
    else:
        with ProcessPoolExecutor(args.jobs) as pool:
            results = list(pool.map(run, seeds))
    fails = report(args.profile, results, max_time)
    for f in fails:
        print(f"✗ objetivo: {f}")
    if not fails:
        print("✓ cumple los objetivos")
    return 0


if __name__ == "__main__":
    sys.exit(main())
