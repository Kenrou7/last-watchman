"""Corre partidas completas con un bot, con dt y semilla fijos. Sin pantalla.

Lo usa `scripts/simulate.py`; ver README → "Simulación de dificultad".
"""

import statistics
from collections.abc import Sequence
from dataclasses import dataclass

from game.bot import Bot
from game.sim_defs import SIM_DT, DifficultyTargets
from game.state import GameState


@dataclass(frozen=True)
class RunResult:
    seed: int
    time: float  # s sobrevividos (o el tope si no murió)
    level: int
    kills: int
    died: bool


def run_bot(bot: Bot, seed: int, max_time: float, dt: float = SIM_DT) -> RunResult:
    """Juega una partida hasta morir o llegar a `max_time` segundos."""
    state = GameState(seed=seed)
    while not state.game_over and state.elapsed < max_time:
        if state.choosing:
            assert state.upgrades.offer is not None  # choosing implica oferta
            state.choose(bot.pick_upgrade(state.upgrades.offer))
            continue
        state.update(dt, bot.steer(state))
    return RunResult(
        seed=seed,
        time=state.elapsed,
        level=state.experience.level,
        kills=state.kills,
        died=state.game_over,
    )


def median_time(results: Sequence[RunResult]) -> float:
    return statistics.median(r.time for r in results)


def check_idle(results: Sequence[RunResult], targets: DifficultyTargets) -> list[str]:
    """Objetivos incumplidos por el bot quieto (lista vacía = cumple)."""
    late = [r.seed for r in results if r.time >= targets.idle_max]
    return [f"sobrevive {targets.idle_max:.0f}s o más (semillas {late})"] if late else []


def check_skilled(results: Sequence[RunResult], targets: DifficultyTargets) -> list[str]:
    """Objetivos incumplidos por el bot hábil (lista vacía = cumple)."""
    fails = []
    med = median_time(results)
    if not targets.skilled_median_min <= med <= targets.skilled_median_max:
        fails.append(
            f"mediana {med:.0f}s fuera de "
            f"[{targets.skilled_median_min:.0f}, {targets.skilled_median_max:.0f}]s"
        )
    long = [r.seed for r in results if r.time >= targets.skilled_never]
    if long:
        fails.append(f"llega a {targets.skilled_never:.0f}s (semillas {long})")
    return fails
