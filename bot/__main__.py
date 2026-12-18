from __future__ import annotations

import asyncio
import logging
import os

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.types import BotCommand

from . import database as db
from .config import config
from .handlers import setup_routers
from .handlers.backup import auto_restore
from .keepalive import start_web, stop_web
from .middlewares import ForceSubMiddleware, MaintenanceMiddleware
from .scheduler import setup_scheduler, shutdown_scheduler
from .session_gen import manager

log = logging.getLogger("bot")


async def set_commands(bot: Bot) -> None:
    await bot.set_my_commands(
        [
            BotCommand(command="start", description="Start / naya session banao"),
            BotCommand(command="help", description="Kaise use karein"),
            BotCommand(command="cancel", description="Process cancel karo"),
        ]
    )


async def main() -> None:
    config.validate()
    logging.basicConfig(
        level=getattr(logging, config.log_level, logging.INFO),
        format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
    )

    await db.init_db()
    log.info("Database connected: %s", config.db_name)

    bot = Bot(config.bot_token, default=DefaultBotProperties(parse_mode=ParseMode.HTML))
    dp = Dispatcher(storage=MemoryStorage())

    dp.message.outer_middleware(MaintenanceMiddleware())
    dp.callback_query.outer_middleware(MaintenanceMiddleware())
    dp.message.outer_middleware(ForceSubMiddleware())
    dp.callback_query.outer_middleware(ForceSubMiddleware())

    dp.include_router(setup_routers())

    runner = await start_web()
    setup_scheduler(bot)
    await set_commands(bot)

    me = await bot.get_me()
    log.info("Bot started as @%s", me.username)

    await auto_restore(bot)
    await manager.cleanup()

    try:
        await dp.start_polling(bot, allowed_updates=dp.resolve_used_update_types())
    finally:
        shutdown_scheduler()
        await stop_web(runner)
        await db.close_db()
        await bot.session.close()
        log.info("Shutdown complete")


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except (KeyboardInterrupt, SystemExit):
        pass
