import asyncio

from game.app import run


async def main():
    await run()


asyncio.run(main())
