import asyncio

import pygame  # noqa: F401  (the browser build looks for this import here)

from lost_puppy.app import App


async def main():
    await App().run()


asyncio.run(main())
