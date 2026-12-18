from __future__ import annotations

import logging

from aiogram import Router
from aiogram.types import ErrorEvent

from ..i18n import t

log = logging.getLogger(__name__)
router = Router(name="errors")


@router.errors()
async def on_error(event: ErrorEvent, lang: str = "en") -> bool:
    log.exception("Unhandled error: %s", event.exception)
    update = event.update
    try:
        if update.message:
            await update.message.answer(t("err_generic", lang, error=str(event.exception)[:150]))
        elif update.callback_query and update.callback_query.message:
            await update.callback_query.answer(t("err_generic", lang, error="")[:190], show_alert=True)
    except Exception:
        pass
    return True
