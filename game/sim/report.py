"""Texto de los informes de `scripts/simulate.py`. Sin pantalla, testeable."""

from collections import Counter
from collections.abc import Sequence

from game.sim.campaign import CampaignResult
from game.world.wave_defs import BOSS_EVERY

STUCK = "✗"  # se cortó contra este jefe
PENDING = "-"  # no llegó a este jefe


def fmt_time(seconds: float) -> str:
    m, s = divmod(int(seconds), 60)
    return f"{m:2d}:{s:02d}"


def causes_lines(causes: Counter[str]) -> list[str]:
    """Una línea por causa, de más a menos frecuente, con porcentaje."""
    total = sum(causes.values())
    return [
        f"  {cause:<18} {n:4d}  {n / total:4.0%}"
        for cause, n in sorted(causes.items(), key=lambda kv: (-kv[1], kv[0]))
    ]


def chain_cell(result: CampaignResult, boss: int) -> str:
    tries = result.boss_tries.get(boss)
    if tries is not None:
        return str(tries)
    return STUCK if result.stuck_at == boss else PENDING


def chain_table(results: Sequence[CampaignResult], max_level: int) -> list[str]:
    """Una fila por semilla: intento en que venció a cada jefe, total de intentos y nivel."""
    bosses = range(BOSS_EVERY, max_level, BOSS_EVERY)
    head = "semilla  " + " ".join(f"j{b:<4d}" for b in bosses) + " intentos  nv.juego"
    rows = [head]
    for r in results:
        cells = " ".join(f"{chain_cell(r, b):<5}" for b in bosses)
        rows.append(f"{r.seed:6d}   {cells} {len(r.attempts):8d}  {r.reached:8d}")
    return rows
