"""Intentos encadenados: el bot muere, continúa desde el punto de guardado y reintenta.

Mide cuántos intentos le lleva vencer a cada jefe conservando el progreso (monedas
gastadas en la tienda, mejoras y armas guardadas), como lo juega una persona.
Lógica pura; lo usa `scripts/simulate.py --chain`. Ver README → "Simulación de dificultad".
"""

from collections import Counter
from collections.abc import Sequence
from dataclasses import dataclass

from game.core.state import GameState
from game.sim.bot import Bot
from game.sim.sim_defs import SIM_DT, SIM_MAX_TIME, DifficultyTargets
from game.sim.simulation import run_finished, sim_step
from game.world.wave_defs import BOSS_EVERY

UNKNOWN_CAUSE = "desconocida"  # murió sin que quede registrado el golpe


@dataclass(frozen=True)
class Attempt:
    """Un intento: desde `start_level` hasta `reached_level`."""

    start_level: int
    reached_level: int
    died: bool
    cause: str | None  # causa del último golpe si murió
    time: float  # s del intento


@dataclass(frozen=True)
class CampaignResult:
    """Resultado de encadenar intentos con una semilla.

    boss_tries: nivel de jefe -> en qué intento contra ese jefe lo venció. El intento
                que vence al jefe anterior cuenta como el 1.º contra el siguiente.
    stuck_at:   nivel del jefe donde superó el máximo de intentos y se cortó (o None).
    reached:    nivel de juego máximo alcanzado.
    """

    seed: int
    boss_tries: dict[int, int]
    attempts: tuple[Attempt, ...]
    stuck_at: int | None
    reached: int


def next_boss_level(level: int) -> int:
    """El jefe que falta vencer desde `level`: el próximo múltiplo de BOSS_EVERY."""
    return -(-level // BOSS_EVERY) * BOSS_EVERY


def run_campaign(
    bot: Bot,
    seed: int,
    max_level: int,
    max_tries: int,
    max_time: float = SIM_MAX_TIME,
    dt: float = SIM_DT,
) -> CampaignResult:
    """Juega intentos seguidos con un solo `GameState`, hasta `max_level` o quedar trabado.

    Cada intento termina al morir, al llegar a `max_level` o a `max_time` s. Al morir,
    el bot gasta sus monedas (`bot.shop`) y se continúa desde el punto de guardado,
    igual que hace el juego solo. Si un jefe pasa de `max_tries` intentos, se corta.
    """
    state = GameState(seed=seed)
    boss_tries: dict[int, int] = {}
    attempts: list[Attempt] = []
    tries = 1  # intento actual contra el jefe que viene
    last_boss = 0
    reached = state.game_level.level
    stuck_at: int | None = None
    while True:
        start = state.game_level.level
        while not run_finished(state, max_level, max_time):
            sim_step(state, bot, dt)
            cp = state.profile.checkpoint
            if cp is not None and cp.boss_level != last_boss:
                boss_tries[cp.boss_level] = tries
                last_boss = cp.boss_level
                tries = 1
            reached = max(reached, state.game_level.level)
        died = state.game_over
        cause = state.player.last_hit if died else None
        attempts.append(Attempt(start, state.game_level.level, died, cause, state.elapsed))
        if not died:
            break
        tries += 1
        if tries > max_tries:
            stuck_at = next_boss_level(state.game_level.level)
            break
        bot.shop(state)
        state.continue_run()
    return CampaignResult(seed, boss_tries, tuple(attempts), stuck_at, reached)


def death_causes(attempts: Sequence[Attempt]) -> Counter[str]:
    """Cuántas veces murió por cada causa (solo los intentos que terminaron en muerte)."""
    return Counter(a.cause or UNKNOWN_CAUSE for a in attempts if a.died)


def check_chain(results: Sequence[CampaignResult], targets: DifficultyTargets) -> list[str]:
    """Objetivos incumplidos encadenando intentos (lista vacía = cumple)."""
    fails = []
    for r in results:
        for boss in range(BOSS_EVERY, targets.chain_level + 1, BOSS_EVERY):
            tries = r.boss_tries.get(boss)
            if tries is None:
                fails.append(f"semilla {r.seed}: no vence al jefe {boss}")
                break
            if tries > targets.chain_max_tries:
                fails.append(
                    f"semilla {r.seed}: el jefe {boss} necesita {tries} intentos "
                    f"(máximo {targets.chain_max_tries})"
                )
    final = targets.chain_level
    hard = sum(1 for r in results if r.boss_tries.get(final, 0) >= targets.final_min_tries)
    if hard * 2 <= len(results):
        fails.append(
            f"el jefe {final} necesita {targets.final_min_tries} intentos o más "
            f"solo en {hard} de {len(results)} semillas (se pide más de la mitad)"
        )
    return fails
