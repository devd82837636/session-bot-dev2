from __future__ import annotations

import asyncio
import logging

from aiohttp import web

from . import database as db
from .config import config

log = logging.getLogger(__name__)


async def _health(request: web.Request) -> web.Response:
    try:
        await db.db().command("ping")
        db_ok = True
    except Exception:
        db_ok = False
    return web.json_response({"status": "ok", "db": db_ok})


async def _root(request: web.Request) -> web.Response:
    return web.Response(text="Session bot is alive.")


async def start_web() -> web.AppRunner:
    app = web.Application()
    app.router.add_get("/", _root)
    app.router.add_get("/health", _health)
    runner = web.AppRunner(app)
    await runner.setup()
    site = web.TCPSite(runner, "0.0.0.0", config.port)
    await site.start()
    log.info("Keepalive server on port %s", config.port)
    return runner


async def stop_web(runner: web.AppRunner | None) -> None:
    if runner is not None:
        await runner.cleanup()


async def self_ping_loop(url: str | None) -> None:
    if not url:
        return
    import aiohttp

    while True:
        await asyncio.sleep(300)
        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(url, timeout=15) as resp:
                    await resp.text()
        except Exception:
            pass
