"""Adaptador de PostHog: clave, id anónimo y envío con `fetch` del navegador.

Solo el adaptador (como game/core/clipboard.py); la cola y los eventos están en
game/telemetry/telemetry.py. En desktop y en hosts que no son de producción no hay
sender y no se envía nada.
"""

import json
import logging
import sys
import uuid
from pathlib import Path
from typing import Any

from game.core.hosts import is_production_host
from game.telemetry import telemetry_config
from game.telemetry.telemetry import Sender

log = logging.getLogger(__name__)

# `fetch` asíncrono y sin esperar la respuesta: no bloquea el juego ni reintenta. `keepalive`
# deja salir el pedido aunque se cierre la pestaña. Un error de red (adblock) queda en la
# consola del navegador como debug.
_FETCH_JS = """(function (url, body) {
  fetch(url, {
    method: "POST",
    keepalive: true,
    headers: {"Content-Type": "application/json"},
    body: body
  }).catch(function (e) { console.debug("telemetry:", e); });
})(%s, %s)"""


def payload(key: str, batch: list[dict[str, object]]) -> str:
    """El cuerpo del pedido `/batch/` de PostHog."""
    return json.dumps({"api_key": key, "batch": batch})


def read_key(path: Path) -> str | None:
    """La clave pública del proyecto; None si el archivo no está o está vacío."""
    if not path.exists():
        return None
    return path.read_text(encoding="utf-8").strip() or None


def anon_id(local_storage: Any) -> str:
    """El id anónimo del navegador: aleatorio, se crea la primera vez y se guarda."""
    existing = local_storage.getItem(telemetry_config.ANON_ID_KEY)
    if existing:
        return str(existing)
    new = uuid.uuid4().hex
    local_storage.setItem(telemetry_config.ANON_ID_KEY, new)
    return new


def fetch_script(url: str, body: str) -> str:
    """El JS que hace el POST; url y cuerpo van escapados como literales."""
    return _FETCH_JS % (json.dumps(url), json.dumps(body))


def web_anon_id() -> str:
    """`anon_id` con el localStorage del navegador (solo en pygbag)."""
    import platform  # noqa: PLC0415  # en pygbag, `platform.window` es el window de JS

    return anon_id(platform.window.localStorage)  # type: ignore[attr-defined]


class PostHogSender:
    def __init__(self, key: str, host: str = telemetry_config.POSTHOG_HOST) -> None:
        self.key = key
        self.url = host.rstrip("/") + "/batch/"

    def send(self, batch: list[dict[str, object]]) -> None:
        import platform  # noqa: PLC0415  # en pygbag, `platform.window` es el window de JS

        window = platform.window  # type: ignore[attr-defined]  # lo agrega pygbag
        window.eval(fetch_script(self.url, payload(self.key, batch)))


def create_sender(host: str | None, key_path: Path = telemetry_config.KEY_PATH) -> Sender | None:
    """El sender real, o None si no corresponde: fuera del navegador, fuera de producción
    (desktop, local, previews) o sin clave. Nunca loguea la clave."""
    if sys.platform != "emscripten":
        log.info("Métricas: no disponibles (no es el navegador)")
        return None
    if not is_production_host(host):
        log.info("Métricas: no disponibles (host %r no es de producción)", host)
        return None
    key = read_key(key_path)
    if key is None:
        log.info("Métricas: no disponibles (sin clave)")
        return None
    log.info("Métricas: disponibles (se envían solo con permiso del jugador)")
    return PostHogSender(key)
