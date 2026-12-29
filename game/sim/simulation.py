"""Corre partidas completas con un bot, con dt y semilla fijos. Sin pantalla.

Lo usa `scripts/simulate.py`; ver README → "Simulación de dificultad".
La dificultad se mide en nivel de juego alcanzado (no en tiempo).
"""

from collections.abc import Sequence
from dataclasses import dataclass

from game.core.state import GameState
from game.sim.bot import Bot, Decision
from game.sim.sim_defs import SIM_DT, SIM_MAX_TIME, DifficultyTargets
from game.ui.menu import Screen


@dataclass(frozen=True)
class RunResult:
    seed: int
    game_level: int  # nivel de juego alcanzado
    time: float  # s sobrevividos (estadística)
    level: int  # nivel del jugador
    kills: int
    died: bool
    cause: str | None = None  # causa del último golpe si murió (game/combat/damage_causes.py)


@dataclass(frozen=True)
class StepInfo:
    """Qué pasó en un paso: la mejora elegida, o lo que decidió el bot al jugar."""

    picked: str | None = None
    decision: Decision | None = None


def run_finished(state: GameState, max_level: int, max_time: float) -> bool:
    """La partida terminó: murió, llegó al nivel de juego `max_level` o a `max_time` s."""
    return state.game_over or state.game_level.level >= max_level or state.elapsed >= max_time


def sim_step(state: GameState, bot: Bot, dt: float = SIM_DT) -> StepInfo:
    """Un paso de la partida: o el bot elige una mejora, o se juegan `dt` segundos.

    Lo comparten `run_bot` (sin pantalla) y el modo visual (game/sim/watch.py): los
    dos hacen exactamente lo mismo, por eso dan el mismo resultado.
    """
    if state.reading:  # páginas, final y bienvenida frenan el juego tras un jefe
        state.close_page()
        return StepInfo()
    if state.screen is Screen.FINALE:
        state.skip_finale()
        return StepInfo()
    if state.welcoming:
        state.dismiss_welcome()
        return StepInfo()
    if state.pending_count and not state.choosing:
        state.open_pending()  # el bot elige apenas sube, como si pausara al toque
    if state.choosing:
        offer = state.active_offer.offer
        assert offer is not None  # choosing implica oferta
        index = bot.pick_upgrade(offer)
        state.choose(index)
        return StepInfo(picked=offer[index] if 0 <= index < len(offer) else None)
    bot.use_skills(state)
    bot.use_consumables(state)
    decision = bot.decide(state)
    state.update(dt, decision.move)
    return StepInfo(decision=decision)


def result_of(state: GameState, seed: int) -> RunResult:
    return RunResult(
        seed=seed,
        game_level=state.game_level.level,
        time=state.elapsed,
        level=state.experience.level,
        kills=state.kills,
        died=state.game_over,
        cause=state.player.last_hit if state.game_over else None,
    )


def run_bot(
    bot: Bot, seed: int, max_level: int, max_time: float = SIM_MAX_TIME, dt: float = SIM_DT
) -> RunResult:
    """Juega una partida hasta morir, llegar al nivel de juego `max_level` o a `max_time` s."""
    state = GameState(seed=seed)
    while not run_finished(state, max_level, max_time):
        sim_step(state, bot, dt)
    return result_of(state, seed)


def check_idle(results: Sequence[RunResult], targets: DifficultyTargets) -> list[str]:
    """Objetivos incumplidos por el bot quieto (lista vacía = cumple)."""
    far = [r.seed for r in results if r.game_level >= targets.idle_max]
    return [f"llega al nivel {targets.idle_max} o más (semillas {far})"] if far else []


def check_first_try(results: Sequence[RunResult], targets: DifficultyTargets) -> list[str]:
    """Objetivos incumplidos por el hábil en su primer intento (lista vacía = cumple).

    Vence al jefe de `first_boss` si llega a un nivel de juego mayor.
    """
    wins = sum(1 for r in results if r.game_level > targets.first_boss)
    share = wins / len(results)
    if targets.first_try_min <= share <= targets.first_try_max:
        return []
    return [
        f"vence al jefe {targets.first_boss} en el primer intento en {share:.0%} de las "
        f"semillas, fuera de [{targets.first_try_min:.0%}, {targets.first_try_max:.0%}]"
    ]
