"""Corre partidas completas con un bot, con dt y semilla fijos. Sin pantalla.

Lo usa `scripts/simulate.py`; ver README → "Simulación de dificultad".
La dificultad se mide en nivel de juego alcanzado (no en tiempo).
"""

import statistics
from collections.abc import Sequence
from dataclasses import dataclass

from game.core.state import GameState
from game.sim.bot import Bot
from game.sim.sim_defs import SIM_DT, SIM_MAX_TIME, DifficultyTargets


@dataclass(frozen=True)
class RunResult:
    seed: int
    game_level: int  # nivel de juego alcanzado
    time: float  # s sobrevividos (estadística)
    level: int  # nivel del jugador
    kills: int
    died: bool


def run_bot(
    bot: Bot, seed: int, max_level: int, max_time: float = SIM_MAX_TIME, dt: float = SIM_DT
) -> RunResult:
    """Juega una partida hasta morir, llegar al nivel de juego `max_level` o a `max_time` s."""
    state = GameState(seed=seed)
    while not state.game_over and state.game_level.level < max_level and state.elapsed < max_time:
        if state.pending_count and not state.choosing:
            state.open_pending()  # el bot elige apenas sube, como si pausara al toque
        if state.choosing:
            offer = state.active_offer.offer
            assert offer is not None  # choosing implica oferta
            state.choose(bot.pick_upgrade(offer))
            continue
        bot.use_skills(state)
        bot.use_consumables(state)
        state.update(dt, bot.steer(state))
    return RunResult(
        seed=seed,
        game_level=state.game_level.level,
        time=state.elapsed,
        level=state.experience.level,
        kills=state.kills,
        died=state.game_over,
    )


def median_level(results: Sequence[RunResult]) -> float:
    return statistics.median(r.game_level for r in results)


def check_idle(results: Sequence[RunResult], targets: DifficultyTargets) -> list[str]:
    """Objetivos incumplidos por el bot quieto (lista vacía = cumple)."""
    far = [r.seed for r in results if r.game_level >= targets.idle_max]
    return [f"llega al nivel {targets.idle_max} o más (semillas {far})"] if far else []


def check_skilled(results: Sequence[RunResult], targets: DifficultyTargets) -> list[str]:
    """Objetivos incumplidos por el bot hábil (lista vacía = cumple)."""
    fails = []
    med = median_level(results)
    if not targets.skilled_median_min <= med <= targets.skilled_median_max:
        fails.append(
            f"mediana nivel {med:g} fuera de "
            f"[{targets.skilled_median_min}, {targets.skilled_median_max}]"
        )
    far = [r.seed for r in results if r.game_level >= targets.skilled_never]
    if far:
        fails.append(f"llega al nivel {targets.skilled_never} (semillas {far})")
    return fails
