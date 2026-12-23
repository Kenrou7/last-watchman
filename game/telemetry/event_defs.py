"""Los eventos que se miden, en un solo lugar: nombre y campos de cada uno.

`Telemetry.track` rechaza un evento que no esté acá o con campos distintos: sumar uno es
agregarlo a `EVENTS` (y el README lo documenta). El tiempo va en segundos enteros.
"""

import re
from dataclasses import dataclass

from game.core.validation import require

_SNAKE_CASE = re.compile(r"[a-z][a-z0-9]*(_[a-z0-9]+)*")


@dataclass(frozen=True)
class EventDef:
    name: str
    properties: tuple[str, ...]
    flush_now: bool = False  # se envía ya: el jugador puede cerrar la pestaña enseguida

    def __post_init__(self) -> None:
        owner = f"evento {self.name!r}"
        require(_SNAKE_CASE.fullmatch(self.name) is not None, owner, "el nombre va en snake_case")
        require(len(self.properties) > 0, owner, "tiene que tener al menos un campo")
        require(len(set(self.properties)) == len(self.properties), owner, "campos repetidos")
        require(
            all(_SNAKE_CASE.fullmatch(p) is not None for p in self.properties),
            owner,
            "los campos van en snake_case",
        )


def _events(*defs: EventDef) -> dict[str, EventDef]:
    names = [d.name for d in defs]
    require(len(set(names)) == len(names), "eventos", "nombres repetidos")
    return {d.name: d for d in defs}


EVENTS: dict[str, EventDef] = _events(
    # shop: niveles de la tienda permanente al empezar
    EventDef("run_started", ("start_level", "shop"), flush_now=True),
    EventDef("level_reached", ("game_level", "time")),
    # category: id de la categoría del jefe (BossTierDef.key); won: lo venció o murió
    EventDef("boss_result", ("game_level", "category", "won")),
    # cause: de dónde vino el último golpe, o "abandon" (game/combat/damage_causes.py)
    EventDef(
        "run_ended",
        ("cause", "game_level", "time", "player_level", "coins"),
        flush_now=True,
    ),
    EventDef("shop_purchase", ("item", "level", "in_run")),
)
