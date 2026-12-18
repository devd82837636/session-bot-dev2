from __future__ import annotations

from typing import Any, Dict, List

from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup


def main_menu() -> InlineKeyboardMarkup:
    from .texts import t

    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text=t("menu_generate"), callback_data="gen:start")],
            [
                InlineKeyboardButton(text=t("menu_help"), callback_data="menu:help"),
                InlineKeyboardButton(text=t("menu_about"), callback_data="menu:about"),
            ],
        ]
    )


def back_menu() -> InlineKeyboardMarkup:
    from .texts import t

    return InlineKeyboardMarkup(
        inline_keyboard=[[InlineKeyboardButton(text=t("back_btn"), callback_data="menu:home")]]
    )


def cancel_kb() -> InlineKeyboardMarkup:
    from .texts import t

    return InlineKeyboardMarkup(
        inline_keyboard=[[InlineKeyboardButton(text=t("cancel_btn"), callback_data="gen:cancel")]]
    )


def session_types() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="Telethon", callback_data="gen:type:telethon")],
            [InlineKeyboardButton(text="Pyrogram v2", callback_data="gen:type:pyrogram2")],
            [InlineKeyboardButton(text="Pyrogram v1", callback_data="gen:type:pyrogram1")],
            [InlineKeyboardButton(text="✖️ Cancel", callback_data="gen:cancel")],
        ]
    )


def after_session() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="🔁 New Session", callback_data="gen:start")],
            [InlineKeyboardButton(text="🏠 Menu", callback_data="menu:home")],
        ]
    )


def force_sub(subs: List[Dict[str, Any]]) -> InlineKeyboardMarkup:
    rows: List[List[InlineKeyboardButton]] = []
    for sub in subs:
        label = sub.get("title") or str(sub.get("chat_id"))
        rows.append([InlineKeyboardButton(text=f"➡️ Join {label}"[:60], url=sub.get("link") or "https://t.me/")])
    rows.append([InlineKeyboardButton(text="✅ Verify", callback_data="vsub:check")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def admin_panel() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text="🔔 Subs", callback_data="adm:subs"),
                InlineKeyboardButton(text="🗂 All Strings", callback_data="as:0"),
            ],
            [
                InlineKeyboardButton(text="📊 Stats", callback_data="adm:stats"),
                InlineKeyboardButton(text="💾 Backup", callback_data="adm:backup"),
            ],
            [
                InlineKeyboardButton(text="🛠 Maintenance", callback_data="adm:maint"),
            ],
        ]
    )


def sub_types() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="public", callback_data="sub:type:public")],
            [InlineKeyboardButton(text="request", callback_data="sub:type:request")],
            [InlineKeyboardButton(text="auto", callback_data="sub:type:auto")],
            [InlineKeyboardButton(text="✖️ Cancel", callback_data="adm:subs")],
        ]
    )


def subs_list(subs: List[Dict[str, Any]]) -> InlineKeyboardMarkup:
    rows = [
        [
            InlineKeyboardButton(
                text=f"🗑 {(sub.get('title') or sub.get('chat_id'))}"[:60],
                callback_data=f"sub:del:{sub['chat_id']}",
            )
        ]
        for sub in subs
    ]
    rows.append([InlineKeyboardButton(text="🧹 Clear All", callback_data="sub:clear")])
    rows.append([InlineKeyboardButton(text="« Back", callback_data="adm:home")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def strings_page(entries: List[Dict[str, Any]], page: int, total_pages: int) -> InlineKeyboardMarkup:
    rows: List[List[InlineKeyboardButton]] = []
    for entry in entries:
        name = entry.get("label") or str(entry.get("user_id"))
        rows.append([InlineKeyboardButton(text=name[:60], callback_data=f"as:{page}:{entry['user_id']}")])

    nav: List[InlineKeyboardButton] = []
    if page > 0:
        nav.append(InlineKeyboardButton(text="« Prev", callback_data=f"as:{page - 1}"))
    nav.append(InlineKeyboardButton(text=f"{page + 1}/{total_pages}", callback_data="as:noop"))
    if page + 1 < total_pages:
        nav.append(InlineKeyboardButton(text="Next »", callback_data=f"as:{page + 1}"))
    if nav:
        rows.append(nav)
    return InlineKeyboardMarkup(inline_keyboard=rows)


def user_detail(user_id: int, page: int) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="🗑 Delete User", callback_data=f"usr:del:{user_id}")],
            [InlineKeyboardButton(text="« Back", callback_data=f"as:{page}")],
        ]
    )
