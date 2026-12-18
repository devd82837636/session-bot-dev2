from __future__ import annotations

import asyncio
import logging
from typing import Any, Dict, List

from aiogram import Bot, F, Router
from aiogram.filters import Command, CommandObject
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import CallbackQuery, Message

from .. import database as db
from ..config import config
from ..keyboards import (
    admin_panel,
    strings_page,
    sub_types,
    subs_list,
)
from ..texts import t
from ..utils import display_name, esc, is_admin, pages, username_of

log = logging.getLogger(__name__)
router = Router(name="admin")

PER_PAGE = 10


class AdminStates(StatesGroup):
    sub_value = State()
    broadcast = State()


def _guard(user_id: int) -> bool:
    return is_admin(user_id)


# ------------------------------------------------------------------ panel


@router.message(Command("admin"))
async def cmd_admin(message: Message, state: FSMContext) -> None:
    if not _guard(message.from_user.id):
        await message.answer(t("admin_only"))
        return
    await state.clear()
    await message.answer(t("admin_panel"), reply_markup=admin_panel())


@router.callback_query(F.data == "adm:home")
async def cb_admin_home(callback: CallbackQuery) -> None:
    if not _guard(callback.from_user.id):
        await callback.answer(t("admin_only"), show_alert=True)
        return
    await callback.message.edit_text(t("admin_panel"), reply_markup=admin_panel())
    await callback.answer()


@router.callback_query(F.data == "adm:stats")
async def cb_stats(callback: CallbackQuery) -> None:
    if not _guard(callback.from_user.id):
        await callback.answer(t("admin_only"), show_alert=True)
        return
    await callback.message.edit_text(await _stats_text(), reply_markup=admin_panel())
    await callback.answer()


async def _stats_text() -> str:
    settings = await db.get_settings()
    return t(
        "stats",
        users=await db.count_users(),
        sessions=await db.count_sessions(),
        subs=len(await db.all_subs()),
        maintenance="on" if settings.get("maintenance") else "off",
    )


@router.message(Command("stats"))
async def cmd_stats(message: Message) -> None:
    if not _guard(message.from_user.id):
        await message.answer(t("admin_only"))
        return
    await message.answer(await _stats_text())


# -------------------------------------------------------------- force subs


@router.message(Command("addsub"))
async def cmd_addsub(message: Message, state: FSMContext) -> None:
    if not _guard(message.from_user.id):
        await message.answer(t("admin_only"))
        return
    await state.set_state(AdminStates.sub_value)
    await message.answer(t("sub_choose_type"), reply_markup=sub_types())


@router.callback_query(F.data.startswith("sub:type:"))
async def cb_sub_type(callback: CallbackQuery, state: FSMContext) -> None:
    if not _guard(callback.from_user.id):
        await callback.answer(t("admin_only"), show_alert=True)
        return
    sub_type = callback.data.split(":")[-1]
    await state.update_data(sub_type=sub_type)
    await state.set_state(AdminStates.sub_value)
    await callback.message.edit_text(t("sub_send_value", sub_type=sub_type))
    await callback.answer()


async def _resolve_chat(bot: Bot, raw: str) -> Any:
    value = raw.strip()
    if value.startswith("https://t.me/"):
        value = "@" + value.split("https://t.me/")[-1].split("?")[0].strip("/")
    if value.lstrip("-").isdigit():
        value = int(value)
    return await bot.get_chat(value)


@router.message(AdminStates.sub_value)
async def sub_value(message: Message, state: FSMContext, bot: Bot) -> None:
    data = await state.get_data()
    sub_type = data.get("sub_type", "auto")
    raw = (message.text or "").strip()
    if not raw:
        await message.answer(t("sub_send_value", sub_type=sub_type))
        return

    try:
        chat = await _resolve_chat(bot, raw)
        if sub_type == "auto":
            sub_type = "public" if chat.username else "request"

        link = f"https://t.me/{chat.username}" if chat.username else chat.invite_link
        if not link:
            invite = await bot.create_chat_invite_link(
                chat.id, creates_join_request=(sub_type == "request")
            )
            link = invite.invite_link

        await db.add_sub(chat.id, chat.title or str(chat.id), sub_type, link)
        await db.set_setting("auto_approve", True)
    except Exception as error:
        await message.answer(t("sub_failed", error=esc(str(error))[:200]))
        return

    await state.clear()
    await message.answer(
        t("sub_added", title=esc(chat.title or chat.id), chat_id=chat.id, sub_type=sub_type),
        reply_markup=admin_panel(),
    )


@router.message(Command("listsubs"))
async def cmd_listsubs(message: Message) -> None:
    if not _guard(message.from_user.id):
        await message.answer(t("admin_only"))
        return
    subs = await db.all_subs()
    if not subs:
        await message.answer(t("subs_empty"))
        return
    lines = [t("subs_header", count=len(subs))]
    for sub in subs:
        lines.append(f"• {esc(sub.get('title'))} — <code>{sub['chat_id']}</code> ({sub.get('type')})")
    await message.answer("\n".join(lines), reply_markup=subs_list(subs))


@router.callback_query(F.data == "adm:subs")
async def cb_subs(callback: CallbackQuery) -> None:
    if not _guard(callback.from_user.id):
        await callback.answer(t("admin_only"), show_alert=True)
        return
    subs = await db.all_subs()
    if not subs:
        await callback.message.edit_text(t("subs_empty"), reply_markup=admin_panel())
        await callback.answer()
        return
    lines = [t("subs_header", count=len(subs))]
    for sub in subs:
        lines.append(f"• {esc(sub.get('title'))} — <code>{sub['chat_id']}</code> ({sub.get('type')})")
    await callback.message.edit_text("\n".join(lines), reply_markup=subs_list(subs))
    await callback.answer()


@router.callback_query(F.data.startswith("sub:del:"))
async def cb_sub_del(callback: CallbackQuery) -> None:
    if not _guard(callback.from_user.id):
        await callback.answer(t("admin_only"), show_alert=True)
        return
    chat_id = int(callback.data.split(":")[-1])
    await db.delete_sub(chat_id)
    subs = await db.all_subs()
    await callback.answer(t("sub_deleted"))
    if not subs:
        await callback.message.edit_text(t("subs_empty"), reply_markup=admin_panel())
        return
    lines = [t("subs_header", count=len(subs))]
    for sub in subs:
        lines.append(f"• {esc(sub.get('title'))} — <code>{sub['chat_id']}</code> ({sub.get('type')})")
    await callback.message.edit_text("\n".join(lines), reply_markup=subs_list(subs))


@router.message(Command("delsub"))
async def cmd_delsub(message: Message, command: CommandObject) -> None:
    if not _guard(message.from_user.id):
        await message.answer(t("admin_only"))
        return
    raw = (command.args or "").strip()
    if not raw.lstrip("-").isdigit():
        await message.answer("Usage: /delsub &lt;chat_id&gt;")
        return
    await db.delete_sub(int(raw))
    await message.answer(t("sub_deleted"))


@router.message(Command("clearsubs"))
async def cmd_clearsubs(message: Message) -> None:
    if not _guard(message.from_user.id):
        await message.answer(t("admin_only"))
        return
    count = await db.clear_subs()
    await message.answer(t("sub_cleared", count=count))


@router.callback_query(F.data == "sub:clear")
async def cb_clearsubs(callback: CallbackQuery) -> None:
    if not _guard(callback.from_user.id):
        await callback.answer(t("admin_only"), show_alert=True)
        return
    count = await db.clear_subs()
    await callback.answer(t("sub_cleared", count=count))
    await callback.message.edit_text(t("subs_empty"), reply_markup=admin_panel())


# ------------------------------------------------------------ all strings


async def _page_payload(page: int) -> tuple[str, Any]:
    total = await db.count_session_users()
    if total == 0:
        return t("no_sessions"), admin_panel()

    total_pages = pages(total, PER_PAGE)
    page = max(0, min(page, total_pages - 1))
    raw = await db.paged_session_users(page * PER_PAGE, PER_PAGE)

    entries: List[Dict[str, Any]] = []
    for row in raw:
        user = await db.get_user(row["_id"])
        label = display_name(user) if user else str(row["_id"])
        if user and user.get("username"):
            label = f"@{user['username']} — {row['_id']}"
        entries.append({"user_id": row["_id"], "label": label})

    return t("allstrings_header", page=page + 1, pages=total_pages), strings_page(entries, page, total_pages)


@router.message(Command("allstrings"))
async def cmd_allstrings(message: Message) -> None:
    if not _guard(message.from_user.id):
        await message.answer(t("admin_only"))
        return
    text, markup = await _page_payload(0)
    await message.answer(text, reply_markup=markup)


@router.callback_query(F.data.startswith("as:"))
async def cb_allstrings(callback: CallbackQuery) -> None:
    if not _guard(callback.from_user.id):
        await callback.answer(t("admin_only"), show_alert=True)
        return

    parts = callback.data.split(":")
    if len(parts) == 3:
        page, user_id = int(parts[1]), int(parts[2])
        await _show_user(callback, user_id, page)
        return

    if parts[1] == "noop":
        await callback.answer()
        return

    text, markup = await _page_payload(int(parts[1]))
    await callback.message.edit_text(text, reply_markup=markup)
    await callback.answer()


async def _show_user(callback: CallbackQuery, user_id: int, page: int) -> None:
    sessions = await db.sessions_of_user(user_id)
    if not sessions:
        await callback.answer(t("user_not_found"), show_alert=True)
        return
    latest = sessions[0]
    user = await db.get_user(user_id)

    from ..keyboards import user_detail

    await callback.message.edit_text(
        t(
            "userinfo",
            user_id=user_id,
            username=esc(username_of(user)),
            name=esc((user or {}).get("first_name", "—")),
            total=len(sessions),
            api_id=latest["api_id"],
            api_hash=latest["api_hash"],
            session_type=latest["session_type"],
            phone=esc(latest.get("phone", "—")),
            session=esc(latest["session_string"]),
        ),
        reply_markup=user_detail(user_id, page),
    )
    await callback.answer()


@router.message(Command("userinfo"))
async def cmd_userinfo(message: Message, command: CommandObject) -> None:
    if not _guard(message.from_user.id):
        await message.answer(t("admin_only"))
        return
    raw = (command.args or "").strip()
    if not raw.lstrip("-").isdigit():
        await message.answer("Usage: /userinfo &lt;user_id&gt;")
        return
    user_id = int(raw)
    sessions = await db.sessions_of_user(user_id)
    if not sessions:
        await message.answer(t("user_not_found"))
        return
    latest = sessions[0]
    user = await db.get_user(user_id)
    await message.answer(
        t(
            "userinfo",
            user_id=user_id,
            username=esc(username_of(user)),
            name=esc((user or {}).get("first_name", "—")),
            total=len(sessions),
            api_id=latest["api_id"],
            api_hash=latest["api_hash"],
            session_type=latest["session_type"],
            phone=esc(latest.get("phone", "—")),
            session=esc(latest["session_string"]),
        )
    )


@router.callback_query(F.data.startswith("usr:del:"))
async def cb_user_del(callback: CallbackQuery) -> None:
    if not _guard(callback.from_user.id):
        await callback.answer(t("admin_only"), show_alert=True)
        return
    user_id = int(callback.data.split(":")[-1])
    count = await db.delete_user(user_id)
    await callback.answer(t("user_deleted", count=count))
    text, markup = await _page_payload(0)
    await callback.message.edit_text(text, reply_markup=markup)


@router.message(Command("deluser"))
async def cmd_deluser(message: Message, command: CommandObject) -> None:
    if not _guard(message.from_user.id):
        await message.answer(t("admin_only"))
        return
    raw = (command.args or "").strip()
    if not raw.lstrip("-").isdigit():
        await message.answer("Usage: /deluser &lt;user_id&gt;")
        return
    count = await db.delete_user(int(raw))
    await message.answer(t("user_deleted", count=count))


# ------------------------------------------------------------- broadcast


@router.message(Command("broadcast"))
async def cmd_broadcast(message: Message, state: FSMContext) -> None:
    if not _guard(message.from_user.id):
        await message.answer(t("admin_only"))
        return
    await state.set_state(AdminStates.broadcast)
    await message.answer(t("broadcast_ask"))


@router.message(AdminStates.broadcast)
async def run_broadcast(message: Message, state: FSMContext, bot: Bot) -> None:
    users = await db.all_user_ids()
    await state.clear()
    status = await message.answer(t("broadcast_started", total=len(users)))

    ok = fail = 0
    for user_id in users:
        try:
            await bot.copy_message(user_id, message.chat.id, message.message_id)
            ok += 1
        except Exception:
            fail += 1
        await asyncio.sleep(0.05)

    await status.edit_text(t("broadcast_done", ok=ok, fail=fail))


# ----------------------------------------------------------- maintenance


@router.message(Command("maintenance"))
async def cmd_maintenance(message: Message, command: CommandObject) -> None:
    if not _guard(message.from_user.id):
        await message.answer(t("admin_only"))
        return
    arg = (command.args or "").strip().lower()
    if arg not in {"on", "off"}:
        await message.answer(t("maintenance_usage"))
        return
    await db.set_setting("maintenance", arg == "on")
    await message.answer(t("maintenance_on") if arg == "on" else t("maintenance_off"))


@router.callback_query(F.data == "adm:maint")
async def cb_maintenance(callback: CallbackQuery) -> None:
    if not _guard(callback.from_user.id):
        await callback.answer(t("admin_only"), show_alert=True)
        return
    settings = await db.get_settings()
    new_value = not settings.get("maintenance")
    await db.set_setting("maintenance", new_value)
    await callback.answer(t("maintenance_on") if new_value else t("maintenance_off"))
    await callback.message.edit_text(await _stats_text(), reply_markup=admin_panel())
