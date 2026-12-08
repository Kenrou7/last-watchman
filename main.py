"""Punto de entrada (desktop y pygbag).

pygbag solo escanea los imports de este archivo para decidir qué paquetes
instalar en el navegador: cualquier paquete de terceros que use `game/`
tiene que importarse acá también, o en la web queda sin instalar.
"""

import asyncio
import logging

import pygame  # noqa: F401  # requerido por pygbag, ver docstring

from game.core.app import run

logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")


async def main():
    await run()


asyncio.run(main())
