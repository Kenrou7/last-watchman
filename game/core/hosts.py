"""Dónde corre el juego: si el host es de producción (Pages o itch.io). Sin pygame.

Lo usan el modo debug (no existe en producción) y las métricas (solo se envían en
producción): una sola regla para las dos cosas.
"""

import sys
from collections.abc import Collection

from game.core import config


def current_host() -> str | None:
    """El host de la página en pygbag; None en desktop."""
    if sys.platform != "emscripten":
        return None
    import platform  # noqa: PLC0415  # en pygbag, `platform.window` es el window de JS

    return str(platform.window.location.hostname)


def is_production_host(
    host: str | None,
    hosts: Collection[str] = config.PRODUCTION_HOSTS,
    suffixes: Collection[str] = config.PRODUCTION_HOST_SUFFIXES,
) -> bool:
    """True en el host de producción exacto o en un subdominio de itch.io.

    None (desktop) y los previews (`*.last-watchman.pages.dev`) no son producción: por
    eso los hosts van exactos y solo los sufijos aceptan subdominios.
    """
    if host is None:
        return False
    host = host.lower()
    return host in hosts or host.endswith(tuple(suffixes))
