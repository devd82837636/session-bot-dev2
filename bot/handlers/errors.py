from __future__ import annotations

import logging

from aiogram import Router
from aiogram.types import ErrorEvent

log = logging.getLogger(__name__)
router = Router(name="errors")


@router.errors()
async def on_error(event: ErrorEvent) -> bool:
    log.exception("Unhandled error: %s", event.exception)
    update = event.update
    try:
        if update.message:
            await update.message.answer("⚠️ Kuch galat ho gaya. /start se dobara try karo.")
        elif update.callback_query and update.callback_query.message:
            await update.callback_query.answer("⚠️ Error, dobara try karo.", show_alert=True)
    except Exception:
        pass
    return True
