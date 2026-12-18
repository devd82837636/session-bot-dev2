from __future__ import annotations

import logging

from aiogram import Bot
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger

from .config import config
from .handlers.admin import digest_text
from .handlers.backup import send_backup
from .session_gen import manager

log = logging.getLogger(__name__)
scheduler = AsyncIOScheduler(timezone=config.timezone)


async def daily_digest(bot: Bot) -> None:
    try:
        await bot.send_message(config.primary_admin, await digest_text())
    except Exception as error:
        log.warning("digest failed: %s", error)


def setup_scheduler(bot: Bot) -> None:
    scheduler.add_job(
        send_backup,
        CronTrigger(hour=config.backup_hour, minute=config.backup_minute, timezone=config.timezone),
        args=[bot, "auto"],
        id="backup",
        replace_existing=True,
    )
    scheduler.add_job(
        daily_digest,
        CronTrigger(hour=config.digest_hour, minute=config.digest_minute, timezone=config.timezone),
        args=[bot],
        id="digest",
        replace_existing=True,
    )
    scheduler.add_job(manager.cleanup, "interval", minutes=5, id="cleanup", replace_existing=True)
    scheduler.start()
    log.info("scheduler up")


def shutdown_scheduler() -> None:
    if scheduler.running:
        scheduler.shutdown(wait=False)
