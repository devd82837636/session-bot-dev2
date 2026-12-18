from __future__ import annotations

from typing import Any, Awaitable, Callable, Dict

from aiogram import BaseMiddleware, Bot
from aiogram.types import CallbackQuery, Message, TelegramObject

from . import database as db
from .config import config
from .handlers.forcesub import needs_sub, send_force_sub
from .i18n import normalize
from .texts_helpers import human_delta
from .i18n import t

ALLOWED_CALLBACKS = ("vsub:", "lang:")


class ContextMiddleware(BaseMiddleware):
    async def __call__(self, handler, event: TelegramObject, data: Dict[str, Any]) -> Any:
        user = data.get("event_from_user")
        lang = config.default_lang
        if user is not None:
            stored = await db.get_user(user.id)
            lang = normalize((stored or {}).get("lang") or getattr(user, "language_code", None))
        data["lang"] = lang
        return await handler(event, data)


class GateMiddleware(BaseMiddleware):
    async def __call__(self, handler, event: TelegramObject, data: Dict[str, Any]) -> Any:
        user = data.get("event_from_user")
        bot: Bot = data["bot"]
        lang = data.get("lang", config.default_lang)
        if user is None:
            return await handler(event, data)

        settings = await db.get_settings()
        is_admin = user.id in config.admin_ids or user.id in (settings.get("mods") or [])

        if not is_admin and settings.get("maintenance"):
            if isinstance(event, CallbackQuery):
                await event.answer(t("maintenance", lang), show_alert=True)
            elif isinstance(event, Message):
                await event.answer(t("maintenance", lang))
            return None

        if not is_admin and isinstance(event, Message):
            blocked = await db.blocked_for(user.id)
            if blocked > 0:
                await event.answer(t("cooldown", lang, time=human_delta(blocked)))
                return None

        if is_admin:
            return await handler(event, data)

        if isinstance(event, CallbackQuery) and str(event.data or "").startswith(ALLOWED_CALLBACKS):
            return await handler(event, data)

        missing = await needs_sub(bot, user.id)
        if not missing:
            return await handler(event, data)

        target = event.message if isinstance(event, CallbackQuery) else event
        if isinstance(event, CallbackQuery):
            await event.answer()
        if target is not None:
            await send_force_sub(target, missing, lang)
        return None
