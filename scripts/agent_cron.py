#!/usr/bin/env python3
"""Lanzador del agente para el cron local.

Despierta a Claude Code solo si:
  1. no hay otro ciclo corriendo (lock),
  2. el presupuesto de uso lo permite,
  3. hay trabajo disponible en Trello (Doing, Bugs o To do sin trabar).
Si no hay cartas pero sobra presupuesto, lo lanza en "modo ocioso" (sumar tests): una vez por
ventana de 5 h, con un tope de IDLE_MAX_5H_POINTS puntos y nunca por encima de FIVE_HOUR_MAX_PCT.

Uso:
  python3 scripts/agent_cron.py            # chequea todo y, si corresponde, lanza el agente
  python3 scripts/agent_cron.py --budget   # solo presupuesto: exit 0 = hay, 1 = no hay
  python3 scripts/agent_cron.py --dry-run  # chequea todo y dice qué haría, sin lanzar

Variables de entorno:
  TRELLO_KEY, TRELLO_TOKEN  API key y token de Trello (https://trello.com/power-ups/admin)

El uso se lee de ~/.claude/usage.json, que escribe el statusline de la skill usage-budget
(solo se actualiza mientras haya un `claude` interactivo abierto en una terminal).

Solo usa la librería estándar. Fail-fast: ante cualquier error, no lanza al agente.
"""

from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import time
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

# --- Configuración -----------------------------------------------------------

BOARD_ID = "6b0b09110603d967805cf117"
LISTS = {
    "backlog": "6b0b09120603d967805cf12d",
    "bugs": "6b0b0a7e44a6ac31fb29a9d1",
    "todo": "6b0b09120603d967805cf12e",
    "doing": "6b0b09120603d967805cf12f",
}
# Una dependencia en alguna de estas listas todavía no está cumplida.
UNFINISHED_LISTS = set(LISTS.values())

WEEKLY_TARGET_PCT = 91.0
DAILY_PCT = 13.0  # 91 / 7, acumulable día a día
FIVE_HOUR_MAX_PCT = 50.0

# Modo ocioso: como mucho 10 puntos de la ventana de 5 h, sin pasar FIVE_HOUR_MAX_PCT.
# Si quedan menos de IDLE_MIN_HEADROOM puntos, no vale la pena arrancar.
IDLE_MAX_5H_POINTS = 10.0
IDLE_MIN_HEADROOM = 2.0

LOCK_MAX_AGE_S = 2 * 60 * 60
AGENT_PROMPT = "Ejecutá un ciclo de trabajo según CLAUDE.md"
IDLE_PROMPT = 'Ejecutá una sesión en modo ocioso según CLAUDE.md (sección "Modo ocioso")'

QUESTION_PREFIX = "🤖 ❓"
CARD_NUMBER_RE = re.compile(r"^\s*(\d+)\s*·")
DEPENDS_RE = re.compile(r"Depende de:\**\s*([0-9 ,]+)")

REPO_ROOT = Path(__file__).resolve().parent.parent
LOCK_FILE = REPO_ROOT / ".agent.lock"
USAGE_FILE = Path.home() / ".claude" / "usage.json"
IDLE_STATE_FILE = REPO_ROOT / ".agent-idle.json"  # última ventana de 5 h con sesión ociosa


def log(msg: str) -> None:
    stamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    print(f"[{stamp}] {msg}", flush=True)


# --- Presupuesto de uso ------------------------------------------------------

def read_usage() -> dict:
    """Lee el uso que guarda el statusline de la skill usage-budget en USAGE_FILE."""
    if not USAGE_FILE.exists():
        raise RuntimeError(
            f"No existe {USAGE_FILE}: abrí `claude` en una terminal para que el statusline lo escriba"
        )
    data = json.loads(USAGE_FILE.read_text())
    limits = data.get("rate_limits") or {}
    five_h = limits.get("five_hour") or {}
    weekly = limits.get("seven_day") or {}
    if five_h.get("used_percentage") is None or weekly.get("used_percentage") is None:
        raise RuntimeError(f"{USAGE_FILE} no tiene used_percentage de five_hour / seven_day")
    if not weekly.get("resets_at"):
        raise RuntimeError(f"{USAGE_FILE} no tiene seven_day.resets_at")
    written_at = data.get("_written_at") or USAGE_FILE.stat().st_mtime
    return {
        "five_hour_pct": float(five_h["used_percentage"]),
        "weekly_pct": float(weekly["used_percentage"]),
        "weekly_resets_at": datetime.fromtimestamp(float(weekly["resets_at"]), timezone.utc),
        # Identifica la ventana de 5 h actual (None si el statusline no lo trae).
        "five_hour_resets_at": five_h.get("resets_at"),
        "age_s": int(time.time() - float(written_at)),
    }


def five_hour_limit() -> float:
    """Tope de 5 h vigente: el general, o el de la sesión ociosa si el agente corre en ese modo."""
    idle_cap = os.environ.get("IDLE_MAX_5H_PCT")
    return min(FIVE_HOUR_MAX_PCT, float(idle_cap)) if idle_cap else FIVE_HOUR_MAX_PCT


def weekly_cap_pct(resets_at: datetime, now: datetime) -> tuple[int, float]:
    """Devuelve (día del ciclo 1..7, tope acumulado permitido hasta hoy)."""
    period_start = resets_at - timedelta(days=7)
    elapsed_days = (now - period_start).total_seconds() / 86400
    day = min(7, max(1, int(elapsed_days) + 1))
    return day, min(WEEKLY_TARGET_PCT, DAILY_PCT * day)


def check_budget(usage: dict) -> bool:
    now = datetime.now(timezone.utc)
    day, cap = weekly_cap_pct(usage["weekly_resets_at"], now)
    five_h = usage["five_hour_pct"]
    weekly = usage["weekly_pct"]
    five_h_max = five_hour_limit()

    ok_weekly = weekly < cap
    ok_five_h = five_h < five_h_max
    idle_note = " (sesión ociosa)" if "IDLE_MAX_5H_PCT" in os.environ else ""
    log(
        f"Uso: 5h {five_h:.1f}% (máx {five_h_max:.0f}%{idle_note}) · "
        f"semanal {weekly:.1f}% (día {day}, tope {cap:.0f}%) · "
        f"dato de hace {usage['age_s'] // 60} min → "
        f"{'OK' if ok_weekly and ok_five_h else 'SIN PRESUPUESTO'}"
    )
    return ok_weekly and ok_five_h


# --- Trello ------------------------------------------------------------------

def trello_get(path: str, **params) -> list | dict:
    key = os.environ.get("TRELLO_KEY")
    token = os.environ.get("TRELLO_TOKEN")
    if not key or not token:
        raise RuntimeError("Faltan TRELLO_KEY / TRELLO_TOKEN")
    params.update(key=key, token=token)
    url = f"https://api.trello.com/1{path}?{urllib.parse.urlencode(params)}"
    with urllib.request.urlopen(url, timeout=30) as resp:
        return json.loads(resp.read())


def card_number(name: str) -> str | None:
    m = CARD_NUMBER_RE.match(name)
    return m.group(1).zfill(2) if m else None


def find_work() -> list[str]:
    """Devuelve una lista legible de motivos para despertar al agente (vacía = nada que hacer)."""
    cards = trello_get(f"/boards/{BOARD_ID}/cards/open", fields="name,idList,desc,pos")
    comments = trello_get(
        f"/boards/{BOARD_ID}/actions", filter="commentCard", limit=1000, fields="data,date"
    )

    # Las acciones vienen de la más nueva a la más vieja: la primera por carta es la última.
    last_comment: dict[str, str] = {}
    for action in comments:
        card_id = action["data"]["card"]["id"]
        last_comment.setdefault(card_id, action["data"]["text"])

    unfinished_numbers = {
        n for c in cards if c["idList"] in UNFINISHED_LISTS and (n := card_number(c["name"]))
    }

    def waiting(card: dict) -> bool:
        return last_comment.get(card["id"], "").startswith(QUESTION_PREFIX)

    def deps_ok(card: dict) -> bool:
        m = DEPENDS_RE.search(card.get("desc") or "")
        if not m:
            return True
        deps = {d.strip().zfill(2) for d in m.group(1).split(",") if d.strip()}
        return not (deps & unfinished_numbers)

    reasons = []
    for card in cards:
        if card["idList"] == LISTS["doing"]:
            reasons.append(f"Doing: {card['name']}")
        elif card["idList"] == LISTS["bugs"] and not waiting(card):
            reasons.append(f"Bug: {card['name']}")
        elif card["idList"] == LISTS["todo"] and not waiting(card) and deps_ok(card):
            reasons.append(f"To do: {card['name']}")
    return reasons


# --- Lock --------------------------------------------------------------------

def acquire_lock() -> bool:
    if LOCK_FILE.exists():
        age = time.time() - LOCK_FILE.stat().st_mtime
        if age < LOCK_MAX_AGE_S:
            log(f"Ya hay un ciclo corriendo (lock de {int(age // 60)} min). Salgo.")
            return False
        log("Lock viejo (>2 h), probablemente de un ciclo caído. Lo reemplazo.")
    LOCK_FILE.write_text(str(os.getpid()))
    return True


# --- Modo ocioso -------------------------------------------------------------

def idle_cap_pct(usage: dict) -> float | None:
    """Tope de 5 h para una sesión ociosa, o None si no corresponde lanzarla.

    Como mucho IDLE_MAX_5H_POINTS puntos sobre el uso actual, sin pasar FIVE_HOUR_MAX_PCT
    (ej. 38% → 48%, 45% → 50%), y una sola sesión por ventana de 5 h.
    """
    window = usage["five_hour_resets_at"]
    if window is None:
        log("Sin dato de la ventana de 5 h: no lanzo sesión ociosa.")
        return None
    if IDLE_STATE_FILE.exists() and json.loads(IDLE_STATE_FILE.read_text()).get("window") == window:
        log("Ya hubo una sesión ociosa en esta ventana de 5 h.")
        return None
    five_h = usage["five_hour_pct"]
    cap = min(five_h + IDLE_MAX_5H_POINTS, FIVE_HOUR_MAX_PCT)
    if cap - five_h < IDLE_MIN_HEADROOM:
        log(f"Margen para sesión ociosa muy chico ({cap - five_h:.1f} puntos).")
        return None
    return cap


def mark_idle_window(usage: dict, cap: float) -> None:
    """Registra la sesión antes de lanzarla, así un corte no la repite en la misma ventana."""
    IDLE_STATE_FILE.write_text(json.dumps({
        "window": usage["five_hour_resets_at"],
        "started_pct": usage["five_hour_pct"],
        "cap_pct": cap,
        "started_at": datetime.now(timezone.utc).isoformat(),
    }))


# --- Main --------------------------------------------------------------------

def launch_agent(prompt: str, extra_env: dict[str, str]) -> int:
    env = {**os.environ, "AGENT_LOCK_HELD": "1", **extra_env}
    result = subprocess.run(["claude", "-p", prompt], cwd=REPO_ROOT, env=env)
    log(f"Agente terminó con código {result.returncode}")
    return result.returncode


def main() -> int:
    args = set(sys.argv[1:])
    dry_run = "--dry-run" in args

    if "--budget" in args:
        try:
            return 0 if check_budget(read_usage()) else 1
        except Exception as exc:  # fail-fast: sin datos = sin presupuesto
            log(f"Error leyendo el uso: {exc}")
            return 1

    if not acquire_lock():
        return 0
    try:
        usage = read_usage()
        if not check_budget(usage):
            return 0
        reasons = find_work()
        if reasons:
            log("Hay trabajo: " + " | ".join(reasons))
            if dry_run:
                log("Dry run: no lanzo al agente.")
                return 0
            return launch_agent(AGENT_PROMPT, {})

        log("Nada disponible en Trello.")
        cap = idle_cap_pct(usage)
        if cap is None:
            return 0
        log(f"Sesión ociosa: de {usage['five_hour_pct']:.1f}% hasta {cap:.1f}% de la ventana de 5 h.")
        if dry_run:
            log("Dry run: no lanzo al agente.")
            return 0
        mark_idle_window(usage, cap)
        return launch_agent(IDLE_PROMPT, {"IDLE_MODE": "1", "IDLE_MAX_5H_PCT": f"{cap:.1f}"})
    except Exception as exc:
        log(f"Error: {exc}")
        return 1
    finally:
        LOCK_FILE.unlink(missing_ok=True)


if __name__ == "__main__":
    sys.exit(main())
