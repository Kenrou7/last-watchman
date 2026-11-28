import asyncio
import logging

from game.app import run

logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")


async def main():
    await run()


asyncio.run(main())
