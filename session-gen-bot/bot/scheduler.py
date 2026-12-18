from __future__ import annotations

import logging

from aiogram import Bot
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger

from .config import config
from .handlers.backup import send_backup
from .session_gen import manager

log = logging.getLogger(__name__)
scheduler = AsyncIOScheduler(timezone=config.timezone)


def setup_scheduler(bot: Bot) -> None:
    scheduler.add_job(
        send_backup,
        CronTrigger(hour=config.backup_hour, minute=config.backup_minute, timezone=config.timezone),
        args=[bot, "auto"],
        id="daily_backup",
        replace_existing=True,
    )
    scheduler.add_job(manager.cleanup, "interval", minutes=5, id="cleanup", replace_existing=True)
    scheduler.start()
    log.info("Scheduler started (daily backup %02d:%02d %s)", config.backup_hour, config.backup_minute, config.timezone)


def shutdown_scheduler() -> None:
    if scheduler.running:
        scheduler.shutdown(wait=False)
