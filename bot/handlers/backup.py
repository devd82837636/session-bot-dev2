from __future__ import annotations

import hashlib
import io
import json
import logging
from typing import Any, Dict

from aiogram import Bot, F, Router
from aiogram.filters import Command
from aiogram.types import BufferedInputFile, CallbackQuery, Message

from .. import database as db
from ..config import config
from ..i18n import t
from ..utils import is_admin, is_owner

log = logging.getLogger(__name__)
router = Router(name="backup")

RESTORE_CACHE: Dict[int, Dict[str, Any]] = {}


async def build_backup_file() -> tuple[BufferedInputFile, int, str]:
    payload = await db.dump_all()
    raw = json.dumps(payload, ensure_ascii=False, indent=1).encode("utf-8")
    digest = hashlib.sha256(raw).hexdigest()
    name = "backup_" + payload["created_at"].replace(":", "-").split(".")[0] + ".json"
    return BufferedInputFile(raw, filename=name), len(raw), digest


async def send_backup(bot: Bot, source: str = "manual") -> Dict[str, Any]:
    result: Dict[str, Any] = {"ok": False, "error": ""}
    try:
        file, size, digest = await build_backup_file()
        caption = (
            f"<b>Backup</b> ({source})\n"
            f"users: {await db.count_users()} | sessions: {await db.count_sessions()}\n"
            f"sha256: <code>{digest[:16]}</code>\n"
            f"Restore: is file ko reply karke /restore"
        )
        sent = await bot.send_document(config.primary_admin, file, caption=caption)
        await db.save_backup_meta(sent.chat.id, sent.message_id, size, digest)

        settings = await db.get_settings()
        channel = settings.get("backup_channel") or config.backup_channel
        if channel:
            try:
                await bot.send_document(
                    channel, BufferedInputFile(file.data, filename=file.filename), caption=caption
                )
            except Exception as error:
                log.warning("Channel backup failed: %s", error)
        result["ok"] = True
    except Exception as error:
        log.exception("Backup failed")
        result["error"] = str(error)[:200]
    return result


@router.message(Command("backup"))
async def cmd_backup(message: Message, lang: str) -> None:
    if not await is_admin(message.from_user.id):
        await message.answer(t("force_sub_pending", lang))
        return
    status = await message.answer("⏳ backup...")
    result = await send_backup(message.bot, "manual")
    await status.edit_text("✅ backup bhej diya" if result["ok"] else f"❌ {result['error']}")


@router.message(Command("restore"))
async def cmd_restore(message: Message, lang: str) -> None:
    if not await is_owner(message.from_user.id):
        await message.answer("⛔ owner only")
        return

    target = message.reply_to_message
    if not target or not target.document:
        await message.answer("Backup JSON ko reply karke /restore bhejo.")
        return

    try:
        buffer = io.BytesIO()
        await message.bot.download(target.document, destination=buffer)
        payload = json.loads(buffer.getvalue().decode("utf-8"))
        if "data" not in payload:
            raise ValueError("invalid backup")
    except Exception as error:
        await message.answer(f"❌ File padh nahi paya: {error}")
        return

    data = payload.get("data") or {}
    RESTORE_CACHE[message.from_user.id] = payload

    from ..keyboards import confirm

    await message.answer(
        f"<b>Dry run</b>\n\n"
        f"users: {len(data.get('users') or [])}\n"
        f"sessions: {len(data.get('sessions') or [])}\n"
        f"subs: {len(data.get('subs') or [])}\n"
        f"referrals: {len(data.get('referrals') or [])}\n"
        f"created: {payload.get('created_at', '?')}\n\n"
        f"Confirm karne pe merge hoga (existing overwrite).",
        reply_markup=confirm("restore", "go", lang),
    )


@router.callback_query(F.data.startswith("adm:backup"))
async def cb_backup(callback: CallbackQuery) -> None:
    if not await is_admin(callback.from_user.id):
        await callback.answer("⛔", show_alert=True)
        return
    await callback.answer("⏳")
    result = await send_backup(callback.bot, "manual")
    await callback.message.answer("✅ backup bhej diya" if result["ok"] else f"❌ {result['error']}")


async def do_restore(bot: Bot, user_id: int) -> str:
    payload = RESTORE_CACHE.pop(user_id, None)
    if not payload:
        return "❌ Koi backup cache me nahi. File reply karke /restore bhejo."
    report = await db.restore_all(payload)
    return "✅ restore: " + json.dumps(report, ensure_ascii=False)


async def auto_restore(bot: Bot) -> None:
    if not config.auto_restore or await db.count_sessions() > 0:
        return
    meta = await db.last_backup()
    if not meta:
        return
    try:
        message = await bot.forward_message(config.primary_admin, meta["chat_id"], meta["message_id"])
        if not message.document:
            return
        buffer = io.BytesIO()
        await bot.download(message.document, destination=buffer)
        payload = json.loads(buffer.getvalue().decode("utf-8"))
        report = await db.restore_all(payload)
        await bot.send_message(
            config.primary_admin, "♻️ auto-restore: " + json.dumps(report, ensure_ascii=False)
        )
    except Exception as error:
        log.warning("Auto restore failed: %s", error)
