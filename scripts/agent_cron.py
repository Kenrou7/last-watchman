#!/usr/bin/env python3
"""Lanzador del agente para el cron local.

Despierta a Claude Code solo si:
  1. no hay otro ciclo corriendo (lock),
  2. el presupuesto de uso lo permite,
  3. hay una carta disponible en Trello. Cada corrida trabaja UNA sola carta, elegida acá:
     Doing > Bugs CRITICAL > To do CRITICAL > Bugs > To do. Con REVIEW_LIMIT_WORK cartas o más
     en To test + Testing, solo Doing y CRITICAL.
Si no hay cartas pero sobra presupuesto (y hay menos de REVIEW_LIMIT_IDLE en revisión), lo lanza
en "modo ocioso" (sumar tests): una vez por ventana de 5 h, con un tope de IDLE_MAX_5H_POINTS
puntos y nunca por encima de FIVE_HOUR_MAX_PCT.

El agente corre con `--output-format stream-json`: sus `rate_limit_event` actualizan USAGE_FILE,
así los chequeos de presupuesto ven el uso real.

Uso:
  python3 scripts/agent_cron.py            # chequea todo y, si corresponde, lanza el agente
  python3 scripts/agent_cron.py --budget   # solo presupuesto: exit 0 = hay, 1 = no hay
  python3 scripts/agent_cron.py --dry-run  # chequea todo y dice qué haría, sin lanzar

Variables de entorno:
  TRELLO_KEY, TRELLO_TOKEN  API key y token de Trello (https://trello.com/power-ups/admin)

El uso se lee de ~/.claude/usage.json: lo escribe el statusline de la skill usage-budget (con un
`claude` interactivo) y este script (con los eventos del agente). Si la hora de reset de una
ventana ya pasó, se asume 0% para esa ventana.

Solo usa la librería estándar. Fail-fast: ante cualquier error, no lanza al agente.
"""

from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import threading
import time
import urllib.parse
import urllib.request
from datetime import UTC, datetime, timedelta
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
# Cartas esperando revisión de Dani: To test + Testing.
REVIEW_LISTS = {"6b0b09120603d967805cf130", "6b0b0951e2ace60d5d3cf8c7"}
# Con esta cantidad en revisión, solo se trabaja Doing y cartas CRITICAL…
REVIEW_LIMIT_WORK = 4
# …y con esta, tampoco corre el modo ocioso.
REVIEW_LIMIT_IDLE = 5
CRITICAL_LABEL = "CRITICAL"

WEEKLY_TARGET_PCT = 91.0
DAILY_PCT = 13.0  # 91 / 7, acumulable día a día
FIVE_HOUR_MAX_PCT = 35.0

# Modo ocioso: como mucho 10 puntos de la ventana de 5 h, sin pasar FIVE_HOUR_MAX_PCT.
# Si quedan menos de IDLE_MIN_HEADROOM puntos, no vale la pena arrancar.
IDLE_MAX_5H_POINTS = 10.0
IDLE_MIN_HEADROOM = 2.0

LOCK_MAX_AGE_S = 2 * 60 * 60
MAX_RUN_S = LOCK_MAX_AGE_S  # red de seguridad: se corta la corrida si pasa este tiempo
AGENT_PROMPT = (
    "Ejecutá un ciclo de trabajo según CLAUDE.md. Carta asignada por el cron: "
    "{name} ({url}). Trabajá solo esa carta y terminá."
)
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
            f"No existe {USAGE_FILE}: abrí `claude` en una terminal"
            " para que el statusline lo escriba"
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
    now_ts = time.time()

    # El dato solo se actualiza con un `claude` interactivo abierto. Si la hora de reset de una
    # ventana ya pasó, el porcentaje guardado es de una ventana vencida: la actual arranca en 0.
    five_h_pct = float(five_h["used_percentage"])
    five_h_window = five_h.get("resets_at")  # identifica la ventana de 5 h (None si no viene)
    if five_h_window and float(five_h_window) <= now_ts:
        log(f"La ventana de 5 h del dato ({five_h_pct:.0f}%) ya se reinició: asumo 0%.")
        five_h_pct = 0.0
        five_h_window = f"after:{five_h_window}"  # ventana nueva, todavía sin dato propio

    weekly_pct = float(weekly["used_percentage"])
    weekly_resets_ts = float(weekly["resets_at"])
    if weekly_resets_ts <= now_ts:
        log(f"La ventana semanal del dato ({weekly_pct:.0f}%) ya se reinició: asumo 0%.")
        weekly_pct = 0.0
        while weekly_resets_ts <= now_ts:
            weekly_resets_ts += 7 * 86400

    return {
        "five_hour_pct": five_h_pct,
        "weekly_pct": weekly_pct,
        "weekly_resets_at": datetime.fromtimestamp(weekly_resets_ts, UTC),
        "five_hour_resets_at": five_h_window,
        "age_s": int(now_ts - float(written_at)),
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
    now = datetime.now(UTC)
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


def is_critical(card: dict) -> bool:
    return any(
        (label.get("name") or "").strip().upper() == CRITICAL_LABEL
        for label in card.get("labels", [])
    )


def find_work() -> tuple[dict | None, int]:
    """Elige la carta que corresponde trabajar ahora (o None) y cuenta las cartas en revisión.

    Prioridad: Doing (se termina siempre) > Bugs CRITICAL > To do CRITICAL > Bugs > To do.
    Con REVIEW_LIMIT_WORK o más cartas en To test + Testing, solo Doing y CRITICAL.
    """
    cards = trello_get(
        f"/boards/{BOARD_ID}/cards/open", fields="name,idList,desc,pos,labels,shortUrl"
    )
    if not isinstance(cards, list):
        raise RuntimeError(f"Trello devolvió {type(cards).__name__} en vez de la lista de cartas")
    cards.sort(key=lambda c: c["pos"])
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

    def available(list_key: str) -> list[dict]:
        return [
            c for c in cards if c["idList"] == LISTS[list_key] and not waiting(c) and deps_ok(c)
        ]

    review_count = sum(1 for c in cards if c["idList"] in REVIEW_LISTS)
    gated = review_count >= REVIEW_LIMIT_WORK
    bugs, todo = available("bugs"), available("todo")
    candidates = [c for c in cards if c["idList"] == LISTS["doing"]]
    candidates += [c for c in bugs if is_critical(c)] + [c for c in todo if is_critical(c)]
    if not gated:
        candidates += [c for c in bugs if not is_critical(c)] + [
            c for c in todo if not is_critical(c)
        ]

    log(
        f"En revisión (To test + Testing): {review_count}"
        + (f" → límite de {REVIEW_LIMIT_WORK}: solo Doing y CRITICAL" if gated else "")
    )
    return (candidates[0] if candidates else None), review_count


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
    IDLE_STATE_FILE.write_text(
        json.dumps(
            {
                "window": usage["five_hour_resets_at"],
                "started_pct": usage["five_hour_pct"],
                "cap_pct": cap,
                "started_at": datetime.now(UTC).isoformat(),
            }
        )
    )


# --- Main --------------------------------------------------------------------


def save_usage_event(info: dict) -> None:
    """Guarda un `rate_limit_event` de `claude -p` en USAGE_FILE, con el formato del statusline.

    Así los chequeos de `--budget` que hace el agente ven el uso real y no el último que
    dejó un `claude` interactivo.
    """
    windows = info.get("unifiedWindows") or {}
    rate_limits = {}
    for key in ("five_hour", "seven_day"):
        w = windows.get(key)
        if w and w.get("utilization") is not None:
            rate_limits[key] = {
                "used_percentage": round(float(w["utilization"]) * 100, 1),
                "resets_at": w.get("resetsAt"),
            }
    if not rate_limits:
        return
    data = json.loads(USAGE_FILE.read_text()) if USAGE_FILE.exists() else {}
    data["rate_limits"] = {**(data.get("rate_limits") or {}), **rate_limits}
    data["_written_at"] = int(time.time())
    tmp = USAGE_FILE.with_suffix(".tmp")
    tmp.write_text(json.dumps(data))
    tmp.replace(USAGE_FILE)
    summary = " · ".join(f"{k} {v['used_percentage']:.0f}%" for k, v in rate_limits.items())
    log(f"Uso actualizado desde el agente: {summary}")


def launch_agent(prompt: str, extra_env: dict[str, str]) -> int:
    """Corre `claude -p` en stream-json.

    Actualiza el uso, loguea el resultado y corta a MAX_RUN_S.
    """
    env = {**os.environ, "AGENT_LOCK_HELD": "1", **extra_env}
    # Con el venv primero en el PATH, `python3`, `pytest` y `pygbag` son los del proyecto y
    # coinciden con los permisos de .claude/settings.json (las rutas `.venv/bin/...` no).
    venv_bin = REPO_ROOT / ".venv" / "bin"
    if not venv_bin.is_dir():
        raise RuntimeError(
            f"No existe {venv_bin}: creá el venv del proyecto antes de lanzar al agente"
        )
    env["PATH"] = f"{venv_bin}{os.pathsep}{env.get('PATH', '')}"
    env["VIRTUAL_ENV"] = str(venv_bin.parent)
    cmd = [
        "claude",
        "-p",
        prompt,
        "--output-format",
        "stream-json",
        "--verbose",
        "--permission-mode",
        "acceptEdits",
    ]
    proc = subprocess.Popen(cmd, cwd=REPO_ROOT, env=env, stdout=subprocess.PIPE, text=True)

    def stop_on_timeout() -> None:
        log("Corrida pasó el tope de tiempo: la corto.")
        proc.terminate()

    timer = threading.Timer(MAX_RUN_S, stop_on_timeout)
    timer.start()
    try:
        assert proc.stdout is not None
        for line in proc.stdout:
            try:
                msg = json.loads(line)
            except json.JSONDecodeError:
                continue
            if msg.get("type") == "rate_limit_event":
                try:
                    save_usage_event(msg.get("rate_limit_info") or {})
                except (
                    Exception
                ) as exc:  # no frenar la corrida por esto: --budget usa el dato previo
                    log(f"No pude guardar el uso: {exc}")
            elif msg.get("type") == "result":
                log(
                    f"Resultado del agente ({msg.get('num_turns')} turnos):\n"
                    f"{msg.get('result', '')}"
                )
        returncode = proc.wait()
    finally:
        timer.cancel()
    log(f"Agente terminó con código {returncode}")
    return returncode


def budget_command() -> int:
    """`--budget`: 0 si hay presupuesto, 1 si no (o si no se pudo leer el uso)."""
    try:
        return 0 if check_budget(read_usage()) else 1
    except Exception as exc:  # fail-fast: sin datos = sin presupuesto
        log(f"Error leyendo el uso: {exc}")
        return 1


def run_idle(usage: dict, review_count: int, dry_run: bool) -> int:
    """Sin cartas disponibles: lanza una sesión ociosa de tests si corresponde."""
    if review_count >= REVIEW_LIMIT_IDLE:
        log(f"{review_count} cartas en revisión (límite {REVIEW_LIMIT_IDLE}): sin sesión ociosa.")
        return 0
    cap = idle_cap_pct(usage)
    if cap is None:
        return 0
    log(f"Sesión ociosa: de {usage['five_hour_pct']:.1f}% hasta {cap:.1f}% de la ventana de 5 h.")
    if dry_run:
        return dry_run_stop()
    mark_idle_window(usage, cap)
    return launch_agent(IDLE_PROMPT, {"IDLE_MODE": "1", "IDLE_MAX_5H_PCT": f"{cap:.1f}"})


def dry_run_stop() -> int:
    log("Dry run: no lanzo al agente.")
    return 0


def main() -> int:
    args = set(sys.argv[1:])
    dry_run = "--dry-run" in args
    if "--budget" in args:
        return budget_command()

    if not acquire_lock():
        return 0
    try:
        usage = read_usage()
        if not check_budget(usage):
            return 0
        card, review_count = find_work()
        if not card:
            log("Nada disponible en Trello.")
            return run_idle(usage, review_count, dry_run)
        log(f"Carta para esta corrida: {card['name']} ({card['shortUrl']})")
        prompt = AGENT_PROMPT.format(name=card["name"], url=card["shortUrl"])
        return dry_run_stop() if dry_run else launch_agent(prompt, {})
    except Exception as exc:
        log(f"Error: {exc}")
        return 1
    finally:
        LOCK_FILE.unlink(missing_ok=True)


if __name__ == "__main__":
    sys.exit(main())
