from __future__ import annotations

import logging

from aiohttp import web

from . import database as db

log = logging.getLogger(__name__)


async def _health(request: web.Request) -> web.Response:
    try:
        await db.db().command("ping")
        ok = True
    except Exception:
        ok = False
    return web.json_response({"status": "ok", "db": ok})


async def _root(request: web.Request) -> web.Response:
    return web.Response(text="alive")


def build_app() -> web.Application:
    app = web.Application()
    app.router.add_get("/", _root)
    app.router.add_get("/health", _health)
    return app


async def start_web(app: web.Application, port: int) -> web.AppRunner:
    runner = web.AppRunner(app)
    await runner.setup()
    await web.TCPSite(runner, "0.0.0.0", port).start()
    log.info("web server on %s", port)
    return runner
