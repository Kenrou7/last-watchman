"""Cola de eventos de métricas: filtra por permiso, junta en lotes y entrega al sender.

Lógica pura, sin pygame ni navegador: el envío real está en game/telemetry/posthog.py.
Un evento solo entra a la cola con permiso del jugador (`consent() is True`) y con un
sender; sin eso `track` no hace nada.
"""

import logging
from collections.abc import Callable
from datetime import UTC, datetime
from typing import Protocol

from game.telemetry import telemetry_config
from game.telemetry.event_defs import EVENTS

log = logging.getLogger(__name__)


class Sender(Protocol):
    def send(self, batch: list[dict[str, object]]) -> None: ...


def _utc_now() -> datetime:
    return datetime.now(UTC)


class Telemetry:
    def __init__(
        self,
        sender: Sender | None,
        consent: Callable[[], bool | None],
        distinct_id: str,
        now: Callable[[], datetime] = _utc_now,
    ) -> None:
        self.sender = sender
        self.consent = consent  # se consulta en cada evento: el jugador lo puede cambiar
        self.distinct_id = distinct_id
        self.now = now
        self.queue: list[dict[str, object]] = []
        self.waited = 0.0  # s desde el primer evento en cola

    @property
    def active(self) -> bool:
        return self.sender is not None and self.consent() is True

    def track(self, event: str, **props: object) -> None:
        """Encola un evento. Un evento desconocido o con otros campos es un error de código."""
        definition = EVENTS.get(event)
        if definition is None:
            raise ValueError(f"evento de métricas desconocido: {event!r}")
        if set(props) != set(definition.properties):
            expected = sorted(definition.properties)
            raise ValueError(f"evento {event!r}: campos {sorted(props)}, esperaba {expected}")
        if not self.active:
            return
        extra = {"distinct_id": self.distinct_id, "$process_person_profile": False}
        self.queue.append(
            {
                "event": event,
                "properties": {**props, **extra},
                "timestamp": self.now().isoformat(),
            }
        )
        if definition.flush_now or len(self.queue) >= telemetry_config.BATCH_SIZE:
            self.flush()

    def tick(self, dt: float) -> None:
        """Una vez por frame: envía lo que lleva esperando `FLUSH_SECONDS`."""
        if not self.queue:
            return
        self.waited += dt
        if self.waited >= telemetry_config.FLUSH_SECONDS:
            self.flush()

    def flush(self) -> None:
        """Entrega la cola al sender. Sin reintentos: lo que falla se pierde."""
        batch, self.queue, self.waited = self.queue, [], 0.0
        if not batch or self.sender is None:
            return
        try:
            self.sender.send(batch)
        except Exception as e:  # noqa: BLE001
            # Única excepción tragada a propósito (carta 41): las métricas nunca pueden
            # afectar al juego, así que un error de red o un adblock solo se loguea.
            log.debug("Métricas: no se pudo enviar (%s): se descarta el lote", e)

    def forget(self) -> None:
        """Descarta lo que esté en cola (el jugador revocó el permiso)."""
        self.queue, self.waited = [], 0.0
