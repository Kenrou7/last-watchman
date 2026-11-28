#!/usr/bin/env python3
"""Lanzador del agente para el cron local.

Despierta a Claude Code solo si:
  1. no hay otro ciclo corriendo (lock),
  2. el presupuesto de uso lo permite,
  3. hay trabajo disponible en Trello (Doing, Bugs o To do sin trabar).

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

LOCK_MAX_AGE_S = 2 * 60 * 60
AGENT_PROMPT = "Ejecutá un ciclo de trabajo según CLAUDE.md"

QUESTION_PREFIX = "🤖 ❓"
CARD_NUMBER_RE = re.compile(r"^\s*(\d+)\s*·")
DEPENDS_RE = re.compile(r"Depende de:\**\s*([0-9 ,]+)")

REPO_ROOT = Path(__file__).resolve().parent.parent
LOCK_FILE = REPO_ROOT / ".agent.lock"
USAGE_FILE = Path.home() / ".claude" / "usage.json"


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
        "age_s": int(time.time() - float(written_at)),
    }


def weekly_cap_pct(resets_at: datetime, now: datetime) -> tuple[int, float]:
    """Devuelve (día del ciclo 1..7, tope acumulado permitido hasta hoy)."""
    period_start = resets_at - timedelta(days=7)
    elapsed_days = (now - period_start).total_seconds() / 86400
    day = min(7, max(1, int(elapsed_days) + 1))
    return day, min(WEEKLY_TARGET_PCT, DAILY_PCT * day)


def check_budget() -> bool:
    usage = read_usage()
    now = datetime.now(timezone.utc)
    day, cap = weekly_cap_pct(usage["weekly_resets_at"], now)
    five_h = usage["five_hour_pct"]
    weekly = usage["weekly_pct"]

    ok_weekly = weekly < cap
    ok_five_h = five_h < FIVE_HOUR_MAX_PCT
    log(
        f"Uso: 5h {five_h:.1f}% (máx {FIVE_HOUR_MAX_PCT:.0f}%) · "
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


# --- Main --------------------------------------------------------------------

def main() -> int:
    args = set(sys.argv[1:])

    if "--budget" in args:
        try:
            return 0 if check_budget() else 1
        except Exception as exc:  # fail-fast: sin datos = sin presupuesto
            log(f"Error leyendo el uso: {exc}")
            return 1

    if not acquire_lock():
        return 0
    try:
        if not check_budget():
            return 0
        reasons = find_work()
        if not reasons:
            log("Nada disponible en Trello. Salgo.")
            return 0
        log("Hay trabajo: " + " | ".join(reasons))
        if "--dry-run" in args:
            log("Dry run: no lanzo al agente.")
            return 0
        env = {**os.environ, "AGENT_LOCK_HELD": "1"}
        result = subprocess.run(["claude", "-p", AGENT_PROMPT], cwd=REPO_ROOT, env=env)
        log(f"Agente terminó con código {result.returncode}")
        return result.returncode
    except Exception as exc:
        log(f"Error: {exc}")
        return 1
    finally:
        LOCK_FILE.unlink(missing_ok=True)


if __name__ == "__main__":
    sys.exit(main())
