from __future__ import annotations

import asyncio
import logging
import signal

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.types import BotCommand, BotCommandScopeDefault

from . import database as db
from .config import VERSION, config
from .handlers import setup_routers
from .handlers.backup import auto_restore
from .keepalive import build_app, start_web
from .middlewares import ContextMiddleware, GateMiddleware
from .scheduler import setup_scheduler, shutdown_scheduler
from .session_gen import manager

log = logging.getLogger("bot")


async def set_commands(bot: Bot) -> None:
    await bot.set_my_commands(
        [
            BotCommand(command="start", description="Start / new session"),
            BotCommand(command="mysessions", description="My sessions"),
            BotCommand(command="check", description="Check a session"),
            BotCommand(command="convert", description="Convert session format"),
            BotCommand(command="language", description="Change language"),
            BotCommand(command="invite", description="Referral link"),
            BotCommand(command="support", description="Contact admin"),
            BotCommand(command="status", description="Bot status"),
            BotCommand(command="cancel", description="Cancel current flow"),
        ],
        scope=BotCommandScopeDefault(),
    )


async def main() -> None:
    config.validate()
    logging.basicConfig(
        level=getattr(logging, config.log_level, logging.INFO),
        format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
    )

    if config.sentry_dsn:
        try:
            import sentry_sdk

            sentry_sdk.init(dsn=config.sentry_dsn, traces_sample_rate=0.1)
        except Exception as error:
            log.warning("sentry init failed: %s", error)

    await db.init_db()
    bot = Bot(config.bot_token, default=DefaultBotProperties(parse_mode=ParseMode.HTML))
    dp = Dispatcher(storage=MemoryStorage())

    dp.message.outer_middleware(ContextMiddleware())
    dp.callback_query.outer_middleware(ContextMiddleware())
    dp.message.outer_middleware(GateMiddleware())
    dp.callback_query.outer_middleware(GateMiddleware())
    dp.include_router(setup_routers())

    app = build_app()
    runner = None
    if config.webhook_url:
        await bot.set_webhook(
            f"{config.webhook_url}/webhook/{config.webhook_secret}",
            secret_token=config.webhook_secret,
            drop_pending_updates=True,
        )
    else:
        runner = await start_web(app, config.port)

    setup_scheduler(bot)
    await set_commands(bot)
    me = await bot.get_me()
    log.info("bot up: @%s v%s", me.username, VERSION)

    await auto_restore(bot)

    loop = asyncio.get_running_loop()
    stop = asyncio.Event()
    for sig in (signal.SIGTERM, signal.SIGINT):
        try:
            loop.add_signal_handler(sig, stop.set)
        except NotImplementedError:
            pass

    try:
        if config.webhook_url:
            await dp.start_webhook(
                bot=bot,
                webhook_url=f"{config.webhook_url}/webhook/{config.webhook_secret}",
                path=f"/webhook/{config.webhook_secret}",
                app=app,
                host="0.0.0.0",
                port=config.port,
                secret_token=config.webhook_secret,
                drop_pending_updates=True,
                allowed_updates=dp.resolve_used_update_types(),
            )
        else:
            await dp.start_polling(bot, allowed_updates=dp.resolve_used_update_types())
    finally:
        try:
            await bot.send_message(config.primary_admin, "⚠️ Bot restart ho raha hai (shutdown).")
        except Exception:
            pass
        shutdown_scheduler()
        await manager.cleanup()
        if runner is not None:
            await runner.cleanup()
        await db.close_db()
        await bot.session.close()
        log.info("shutdown complete")


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except (KeyboardInterrupt, SystemExit):
        pass
