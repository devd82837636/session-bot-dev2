from __future__ import annotations

from typing import Any, Awaitable, Callable, Dict

from aiogram import BaseMiddleware, Bot
from aiogram.types import CallbackQuery, Message, TelegramObject

from . import database as db
from .config import config
from .handlers.forcesub import needs_sub, send_force_sub
from .texts import t

ALLOWED_CALLBACKS = ("vsub:",)


class MaintenanceMiddleware(BaseMiddleware):
    async def __call__(
        self,
        handler: Callable[[TelegramObject, Dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: Dict[str, Any],
    ) -> Any:
        user = data.get("event_from_user")
        if user is None or user.id in config.admin_ids:
            return await handler(event, data)

        settings = await db.get_settings()
        if not settings.get("maintenance"):
            return await handler(event, data)

        if isinstance(event, CallbackQuery):
            await event.answer(t("maintenance"), show_alert=True)
        elif isinstance(event, Message):
            await event.answer(t("maintenance"))
        return None


class ForceSubMiddleware(BaseMiddleware):
    async def __call__(
        self,
        handler: Callable[[TelegramObject, Dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: Dict[str, Any],
    ) -> Any:
        user = data.get("event_from_user")
        bot: Bot = data["bot"]
        if user is None or user.id in config.admin_ids:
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
            await send_force_sub(target, missing)
        return None
