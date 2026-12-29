"""Mide la dificultad haciendo jugar a un bot, sin pantalla.

Uso (ver README → "Simulación de dificultad"):

    python scripts/simulate.py --profile habil --seeds 10
    python scripts/simulate.py --profile quieto --seeds 10 --max-level 6
    python scripts/simulate.py --profile habil --seeds 10 --jobs 5
    python scripts/simulate.py --chain --seeds 10 --jobs 5        # intentos encadenados
    python scripts/simulate.py --watch --profile habil --seed 3   # ver jugar al bot (ventana)

Sin `--chain` imprime por semilla el nivel de juego alcanzado (y tiempo, nivel de jugador,
kills y causa de muerte), el conteo de causas y si se cumplen los objetivos de
game/sim/sim_defs.py (el hábil vence al primer jefe en el primer intento en una fracción
de las semillas; el quieto muere pronto). Semillas 0..N-1 y dt fijo: la misma corrida da
siempre el mismo resultado.

Con `--chain` (solo hábil) el bot, al morir, gasta sus monedas en la tienda, continúa desde
el punto de guardado y reintenta: la tabla dice en qué intento venció a cada jefe ("-" no
llegó, "✗" se cortó por pasar `--max-tries`), seguida del conteo de causas de muerte y de
los objetivos de encadenado.

Con `--watch` abre la ventana y se ve jugar al bot de una semilla (solo escritorio):
teclas 1/2/4/8 velocidad, espacio pausa, N un paso, H panel, R reiniciar, Esc salir.
"""

from __future__ import annotations

import argparse
import os
import sys
from collections.abc import Callable
from concurrent.futures import ProcessPoolExecutor
from functools import partial
from typing import TypeVar

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from game.sim.bot import PROFILES  # noqa: E402 - después de ajustar sys.path
from game.sim.campaign import (  # noqa: E402
    Attempt,
    CampaignResult,
    check_chain,
    death_causes,
    run_campaign,
)
from game.sim.report import causes_lines, chain_table, fmt_time  # noqa: E402
from game.sim.sim_defs import SIM_MAX_TIME, TARGETS  # noqa: E402
from game.sim.simulation import RunResult, check_first_try, check_idle, run_bot  # noqa: E402

T = TypeVar("T")


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--profile", choices=sorted(PROFILES), default="habil")
    parser.add_argument("--seeds", type=int, default=10, help="cantidad de semillas (0..N-1)")
    parser.add_argument(
        "--max-level",
        type=int,
        default=None,
        help="termina al llegar a este nivel de juego "
        "(por defecto: first_boss + 1, o chain_level + 1 con --chain)",
    )
    parser.add_argument(
        "--chain", action="store_true", help="intentos encadenados con el progreso conservado"
    )
    parser.add_argument(
        "--max-tries",
        type=int,
        default=TARGETS.chain_max_tries * 2,
        help="con --chain: intentos por jefe antes de cortar",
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
    if args.max_level is None:
        args.max_level = (TARGETS.chain_level if args.chain else TARGETS.first_boss) + 1
    if args.chain and args.profile != "habil":
        parser.error("--chain solo sirve con --profile habil")
    if args.max_tries < 1:
        parser.error("--max-tries debe ser >= 1")
    if args.seed < 0:
        parser.error("--seed debe ser >= 0")
    if args.seeds < 1 or args.jobs < 1 or args.max_level < 2 or args.minutes <= 0:
        parser.error("--seeds y --jobs deben ser >= 1, --max-level >= 2 y --minutes > 0")
    return args


def report(profile: str, results: list[RunResult], max_level: int) -> list[str]:
    """Imprime la tabla y devuelve los objetivos incumplidos."""
    print(f"perfil {profile} · tope nivel de juego {max_level}")
    print("semilla  nv.juego  tiempo  nv.jugador  kills  murió  causa")
    for r in results:
        died = "sí" if r.died else "no"
        print(
            f"{r.seed:7d}  {r.game_level:8d}  {fmt_time(r.time)}  {r.level:10d}  "
            f"{r.kills:5d}  {died:5}  {r.cause or '-'}"
        )
    attempts = [Attempt(1, r.game_level, r.died, r.cause, r.time) for r in results]
    print("causas de muerte:")
    print("\n".join(causes_lines(death_causes(attempts))) or "  (ninguna murió)")
    if profile == "quieto":
        return check_idle(results, TARGETS)
    if max_level <= TARGETS.first_boss:
        print(f"(con tope nivel {max_level} no se puede verificar el jefe {TARGETS.first_boss})")
    return check_first_try(results, TARGETS)


def report_chain(results: list[CampaignResult], max_level: int, max_tries: int) -> list[str]:
    """Imprime la tabla de intentos por jefe y las causas; devuelve los objetivos incumplidos."""
    print(
        f"perfil habil · encadenado · tope nivel {max_level} · máx. {max_tries} intentos por jefe"
    )
    print("\n".join(chain_table(results, max_level)))
    attempts = [a for r in results for a in r.attempts]
    print("causas de muerte (todas las semillas):")
    print("\n".join(causes_lines(death_causes(attempts))) or "  (ninguna murió)")
    if max_level <= TARGETS.chain_level:
        print(f"(con tope nivel {max_level} no se puede verificar el jefe {TARGETS.chain_level})")
    return check_chain(results, TARGETS)


def run_seed(profile: str, max_level: int, max_time: float, seed: int) -> RunResult:
    """Una partida con un bot nuevo (función de módulo: se puede mandar a otro proceso)."""
    return run_bot(PROFILES[profile](), seed, max_level, max_time)


def run_chain_seed(
    profile: str, max_level: int, max_tries: int, max_time: float, seed: int
) -> CampaignResult:
    """Una campaña con un bot nuevo (también se puede mandar a otro proceso)."""
    return run_campaign(PROFILES[profile](), seed, max_level, max_tries, max_time)


def map_seeds(run: Callable[[int], T], seeds: range, jobs: int) -> list[T]:
    """Corre `run` por semilla, en serie o en `jobs` procesos (mismo resultado, mismo orden)."""
    if jobs == 1:
        return [run(seed) for seed in seeds]
    with ProcessPoolExecutor(jobs) as pool:
        return list(pool.map(run, seeds))


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    if args.watch:
        from game.sim.watch_view import run_watch  # noqa: PLC0415 - pygame solo en este modo

        run_watch(args.profile, args.seed, args.max_level, args.minutes * 60)
        return 0
    seeds = range(args.seeds)
    max_time = args.minutes * 60
    if args.chain:
        chain = partial(run_chain_seed, args.profile, args.max_level, args.max_tries, max_time)
        fails = report_chain(map_seeds(chain, seeds, args.jobs), args.max_level, args.max_tries)
    else:
        single = partial(run_seed, args.profile, args.max_level, max_time)
        fails = report(args.profile, map_seeds(single, seeds, args.jobs), args.max_level)
    for f in fails:
        print(f"✗ objetivo: {f}")
    if not fails:
        print("✓ cumple los objetivos")
    return 0


if __name__ == "__main__":
    sys.exit(main())
