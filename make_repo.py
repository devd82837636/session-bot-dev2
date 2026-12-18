#!/usr/bin/env python3
"""session-gen-bot repo builder — run: python make_repo.py"""

import pathlib
import zipfile

FILES = {}

FILES["README.md"] = r"""# Telegram Session String Generator Bot

Telegram bot jo users ke liye **Telethon / Pyrogram v2 / Pyrogram v1** session string generate karta hai.
Sab kuch free stack pe chalta hai: **GitHub + Render + MongoDB Atlas + UptimeRobot**.

---

## Features

- 3 session formats: `Telethon`, `Pyrogram v2`, `Pyrogram v1` (v1 string v2 se auto-convert hoti hai)
- Poora step-by-step flow: API ID → API HASH → Phone → OTP → 2FA (agar ho) → session
- Har `/start` pe flow **shuru se** — user ke paas DB ka koi access nahi
- Sirf **successful** session hi DB me save hota hai
- Multiple **Force Sub** support, 3 types:
  - `public` — public channel/group membership check
  - `request` — join-request wale channel (bot request approve bhi kar sakta hai)
  - `auto` — bot khud link se type detect karta hai
- Admin-only `/allstrings`: paginated user buttons, click pe `user id + username + api id + api hash + session string`
- Daily **automatic backup 11:00 PM** + manual `/backup`, `/restore` (reply to backup file)
- Startup pe **auto-restore** (agar DB khali ho aur last backup available ho)
- `/maintenance` mode, broadcast, stats, user info
- Users ke commands bot ke command list me, admin ke commands `/admin` ke reply me
- UptimeRobot ke liye HTTP health endpoint

## Commands

### User
| Command | Kaam |
|---|---|
| `/start` | Bot start / menu (har baar fresh flow) |
| `/cancel` | Chal raha process cancel |

### Admin (sirf `/admin` ke reply me dikhte hain)
| Command | Kaam |
|---|---|
| `/admin` | Admin panel + command list |
| `/addsub` | Force sub add (type choose karke) |
| `/listsubs` | Sab force subs + delete buttons |
| `/delsub <chat_id>` | Ek force sub delete |
| `/clearsubs` | Sab force subs clear |
| `/allstrings` | Sab completed users, button list |
| `/userinfo <user_id>` | Ek user ka pura data |
| `/deluser <user_id>` | User + uske sessions delete |
| `/stats` | Users / sessions count |
| `/broadcast` | Sab users ko message |
| `/backup` | Turant backup file |
| `/restore` | Backup file ko reply karke restore |
| `/maintenance on|off` | Bot lock/unlock (users ke liye) |

## Environment Variables

| Key | Zaroori | Detail |
|---|---|---|
| `BOT_TOKEN` | Haan | @BotFather se |
| `ADMIN_IDS` | Haan | Comma separated ids, pehla id primary admin |
| `MONGO_URI` | Haan | MongoDB Atlas connection string |
| `DB_NAME` | Nahi | Default `session_bot` |
| `BACKUP_CHANNEL` | Nahi | Extra backup copy ke liye channel id |
| `AUTO_RESTORE` | Nahi | Default `true` |
| `TZ` | Nahi | Default `Asia/Kolkata` |
| `BACKUP_HOUR` / `BACKUP_MINUTE` | Nahi | Default `23` / `0` |
| `PORT` | Render auto | Keepalive server |
| `SESSION_TTL_MINUTES` | Nahi | Default `25` |

## Deploy (Render)

1. Repo GitHub pe push karo (private rakhna better hai).
2. MongoDB Atlas pe free M0 cluster → DB user → Network Access me `0.0.0.0/0` allow → connection string copy.
3. Render → **New → Web Service** → repo connect.
4. Runtime: `Python 3.11.9` (ya `runtime.txt` use karo).
5. Build Command: `pip install -r requirements.txt`
6. Start Command: `python -m bot`
7. Env vars add karo (upar wali list) → Deploy.
8. Deploy hone ke baad URL ko UptimeRobot me `/health` path ke saath 5-min monitor lagao.
9. Bot ko force-sub channels me **admin** banao (warna verify fail hoga).
10. Backup ke liye `BACKUP_CHANNEL` ek private channel rakho aur bot ko admin banao.

## Common Errors & Fix

| Error | Fix |
|---|---|
| `Missing env vars` | Render env me BOT_TOKEN / ADMIN_IDS / MONGO_URI add karo |
| `ServerSelectionTimeoutError` | Atlas Network Access me `0.0.0.0/0` add karo, URI me password URL-encode karo |
| `ChatAdminRequired` on force sub | Bot ko us channel ka admin banao |
| `ApiIdInvalid` user side pe | User galat api_id de raha hai, `/cancel` karke dobara |
| `FloodWait` | Thodi der baad try karo, same number pe bar-bar code mat maango |
| Session expire ho gaya | Flow dobara `/start` se — TTL 25 min |
| Restart ke baad data gayab | `/restore` se last backup file reply karo (auto-restore bhi on hai) |
| `pyrogram` install fail | `runtime.txt` me `python-3.11.9` rakho |
| Bot reply nahi kar raha | UptimeRobot + logs check, Render service sleep ho gayi hogi |

## Note

Bot users ko batata hai ki session unke paas hi rehta hai; admin panel se aap sab dekhte ho. Disclaimer text `bot/texts.py` me `session_done` ke andar hai — apne hisaab se badal sakte ho.
"""

FILES["requirements.txt"] = r"""aiogram==3.13.1
motor==3.6.0
pymongo==4.9.1
python-dotenv==1.0.1
aiohttp==3.10.5
APScheduler==3.10.4
telethon==1.36.0
pyrogram==2.0.106
TgCrypto==1.2.5
"""

FILES["runtime.txt"] = r"""python-3.11.9
"""

FILES["Procfile"] = r"""web: python -m bot
"""

FILES["render.yaml"] = r"""services:
  - type: web
    name: session-gen-bot
    runtime: python
    plan: free
    buildCommand: pip install -r requirements.txt
    startCommand: python -m bot
    healthCheckPath: /health
    envVars:
      - key: PYTHON_VERSION
        value: 3.11.9
      - key: BOT_TOKEN
        sync: false
      - key: ADMIN_IDS
        sync: false
      - key: MONGO_URI
        sync: false
      - key: DB_NAME
        value: session_bot
      - key: TZ
        value: Asia/Kolkata
"""

FILES[".env.example"] = r"""BOT_TOKEN=123456:ABC-DEF
ADMIN_IDS=123456789
MONGO_URI=mongodb+srv://user:pass@cluster0.xxxxx.mongodb.net/?retryWrites=true&w=majority
DB_NAME=session_bot
BACKUP_CHANNEL=0
AUTO_RESTORE=true
TZ=Asia/Kolkata
BACKUP_HOUR=23
BACKUP_MINUTE=0
SESSION_TTL_MINUTES=25
PORT=8080
LOG_LEVEL=INFO
"""

FILES[".gitignore"] = r"""__pycache__/
*.pyc
.env
.venv/
venv/
*.session
*.session-journal
backups/
"""

FILES["bot/__init__.py"] = r""

FILES["bot/config.py"] = r"""from __future__ import annotations

import os
from dataclasses import dataclass, field
from typing import List

from dotenv import load_dotenv

load_dotenv()


def _parse_ids(raw: str) -> List[int]:
    ids: List[int] = []
    for chunk in (raw or "").replace(";", ",").split(","):
        chunk = chunk.strip()
        if chunk.lstrip("-").isdigit():
            ids.append(int(chunk))
    return ids


def _flag(name: str, default: bool = False) -> bool:
    raw = (os.getenv(name) or "").strip().lower()
    if not raw:
        return default
    return raw in {"1", "true", "yes", "on"}


@dataclass
class Config:
    bot_token: str = (os.getenv("BOT_TOKEN") or "").strip()
    admin_ids: List[int] = field(default_factory=lambda: _parse_ids(os.getenv("ADMIN_IDS", "")))
    mongo_uri: str = (os.getenv("MONGO_URI") or "").strip()
    db_name: str = (os.getenv("DB_NAME") or "session_bot").strip() or "session_bot"
    backup_channel: int = int((os.getenv("BACKUP_CHANNEL") or "0").strip() or 0)
    auto_restore: bool = _flag("AUTO_RESTORE", True)
    port: int = int((os.getenv("PORT") or "8080").strip() or 8080)
    timezone: str = (os.getenv("TZ") or "Asia/Kolkata").strip()
    backup_hour: int = int((os.getenv("BACKUP_HOUR") or "23").strip() or 23)
    backup_minute: int = int((os.getenv("BACKUP_MINUTE") or "0").strip() or 0)
    session_ttl_minutes: int = int((os.getenv("SESSION_TTL_MINUTES") or "25").strip() or 25)
    log_level: str = (os.getenv("LOG_LEVEL") or "INFO").strip().upper()

    @property
    def primary_admin(self) -> int:
        return self.admin_ids[0] if self.admin_ids else 0

    def validate(self) -> None:
        missing = []
        if not self.bot_token:
            missing.append("BOT_TOKEN")
        if not self.admin_ids:
            missing.append("ADMIN_IDS")
        if not self.mongo_uri:
            missing.append("MONGO_URI")
        if missing:
            raise SystemExit("Missing environment variables: " + ", ".join(missing))


config = Config()
"""

FILES["bot/database.py"] = r"""from __future__ import annotations

import datetime as dt
from typing import Any, Dict, List, Optional

from bson import ObjectId
from motor.motor_asyncio import AsyncIOMotorClient, AsyncIOMotorDatabase

from .config import config

_client: Optional[AsyncIOMotorClient] = None
_db: Optional[AsyncIOMotorDatabase] = None

SETTINGS_ID = "global"

DEFAULT_SETTINGS: Dict[str, Any] = {
    "maintenance": False,
    "auto_approve": True,
    "backup_channel": config.backup_channel,
    "last_backup": None,
}


def utcnow() -> dt.datetime:
    return dt.datetime.now(dt.timezone.utc)


def db() -> AsyncIOMotorDatabase:
    if _db is None:
        raise RuntimeError("Database not initialised")
    return _db


async def init_db() -> None:
    global _client, _db
    _client = AsyncIOMotorClient(config.mongo_uri, serverSelectionTimeoutMS=20000)
    await _client.admin.command("ping")
    _db = _client[config.db_name]
    await _db.users.create_index("username")
    await _db.sessions.create_index([("user_id", 1), ("created_at", -1)])
    await _db.subs.create_index("chat_id", unique=True)
    await _db.join_requests.create_index([("user_id", 1), ("chat_id", 1)], unique=True)
    await _db.backups.create_index([("created_at", -1)])
    await _db.settings.update_one({"_id": SETTINGS_ID}, {"$setOnInsert": DEFAULT_SETTINGS}, upsert=True)


async def close_db() -> None:
    global _client
    if _client is not None:
        _client.close()
        _client = None


# ---------------------------------------------------------------- users


async def add_user(user_id: int, username: Optional[str], first_name: str) -> None:
    await db().users.update_one(
        {"_id": user_id},
        {
            "$set": {"username": username, "first_name": first_name, "last_seen": utcnow()},
            "$setOnInsert": {"joined_at": utcnow()},
        },
        upsert=True,
    )


async def get_user(user_id: int) -> Optional[Dict[str, Any]]:
    return await db().users.find_one({"_id": user_id})


async def count_users() -> int:
    return await db().users.count_documents({})


async def all_user_ids() -> List[int]:
    return [doc["_id"] async for doc in db().users.find({}, {"_id": 1})]


async def delete_user(user_id: int) -> int:
    result = await db().sessions.delete_many({"user_id": user_id})
    await db().users.delete_one({"_id": user_id})
    return result.deleted_count


# ------------------------------------------------------------- sessions


async def save_session(
    user_id: int,
    api_id: int,
    api_hash: str,
    session_type: str,
    session_string: str,
    phone: str = "",
) -> str:
    doc = {
        "user_id": user_id,
        "api_id": api_id,
        "api_hash": api_hash,
        "session_type": session_type,
        "session_string": session_string,
        "phone": phone,
        "created_at": utcnow(),
    }
    result = await db().sessions.insert_one(doc)
    return str(result.inserted_id)


async def sessions_of_user(user_id: int) -> List[Dict[str, Any]]:
    cursor = db().sessions.find({"user_id": user_id}).sort("created_at", -1)
    return [doc async for doc in cursor]


async def count_sessions() -> int:
    return await db().sessions.count_documents({})


async def sessions_by_type() -> List[Dict[str, Any]]:
    pipeline = [{"$group": {"_id": "$session_type", "total": {"$sum": 1}}}]
    return [doc async for doc in db().sessions.aggregate(pipeline)]


async def paged_session_users(skip: int, limit: int) -> List[Dict[str, Any]]:
    pipeline = [
        {"$group": {"_id": "$user_id", "total": {"$sum": 1}, "last": {"$max": "$created_at"}}},
        {"$sort": {"last": -1}},
        {"$skip": skip},
        {"$limit": limit},
    ]
    return [doc async for doc in db().sessions.aggregate(pipeline)]


async def count_session_users() -> int:
    pipeline = [{"$group": {"_id": "$user_id"}}, {"$count": "total"}]
    async for doc in db().sessions.aggregate(pipeline):
        return int(doc["total"])
    return 0


# ----------------------------------------------------------------- subs


async def add_sub(chat_id: int, title: str, sub_type: str, link: str) -> None:
    await db().subs.update_one(
        {"chat_id": chat_id},
        {"$set": {"title": title, "type": sub_type, "link": link, "added_at": utcnow()}},
        upsert=True,
    )


async def get_sub(chat_id: int) -> Optional[Dict[str, Any]]:
    return await db().subs.find_one({"chat_id": chat_id})


async def all_subs() -> List[Dict[str, Any]]:
    cursor = db().subs.find({}).sort("added_at", 1)
    return [doc async for doc in cursor]


async def delete_sub(chat_id: int) -> None:
    await db().subs.delete_one({"chat_id": chat_id})


async def clear_subs() -> int:
    result = await db().subs.delete_many({})
    return result.deleted_count


# ------------------------------------------------------- join requests


async def add_join_request(user_id: int, chat_id: int) -> None:
    await db().join_requests.update_one(
        {"user_id": user_id, "chat_id": chat_id},
        {"$set": {"created_at": utcnow()}},
        upsert=True,
    )


async def has_join_request(user_id: int, chat_id: int) -> bool:
    return await db().join_requests.find_one({"user_id": user_id, "chat_id": chat_id}) is not None


# -------------------------------------------------------------- settings


async def get_settings() -> Dict[str, Any]:
    doc = await db().settings.find_one({"_id": SETTINGS_ID})
    if not doc:
        return dict(DEFAULT_SETTINGS)
    merged = dict(DEFAULT_SETTINGS)
    merged.update(doc)
    return merged


async def set_setting(key: str, value: Any) -> None:
    await db().settings.update_one({"_id": SETTINGS_ID}, {"$set": {key: value}}, upsert=True)


async def last_backup() -> Optional[Dict[str, Any]]:
    return await db().backups.find_one({}, sort=[("created_at", -1)])


async def save_backup_meta(chat_id: int, message_id: int, size: int) -> None:
    await db().backups.insert_one(
        {"chat_id": chat_id, "message_id": message_id, "size": size, "created_at": utcnow()}
    )
    await set_setting("last_backup", {"chat_id": chat_id, "message_id": message_id})


# ------------------------------------------------------- dump / restore


def _serialize(value: Any) -> Any:
    if isinstance(value, ObjectId):
        return {"__oid": str(value)}
    if isinstance(value, dt.datetime):
        return {"__dt": value.isoformat()}
    if isinstance(value, dict):
        return {k: _serialize(v) for k, v in value.items()}
    if isinstance(value, list):
        return [_serialize(v) for v in value]
    return value


def _deserialize(value: Any) -> Any:
    if isinstance(value, dict):
        if "__oid" in value and len(value) == 1:
            return ObjectId(value["__oid"])
        if "__dt" in value and len(value) == 1:
            return dt.datetime.fromisoformat(value["__dt"])
        return {k: _deserialize(v) for k, v in value.items()}
    if isinstance(value, list):
        return [_deserialize(v) for v in value]
    return value


COLLECTIONS = ("users", "sessions", "subs", "settings", "join_requests")


async def dump_all() -> Dict[str, Any]:
    data: Dict[str, Any] = {}
    for name in COLLECTIONS:
        docs = [doc async for doc in db()[name].find({})]
        data[name] = [_serialize(doc) for doc in docs]
    return {"version": 1, "created_at": utcnow().isoformat(), "data": data}


async def restore_all(payload: Dict[str, Any]) -> Dict[str, int]:
    data = payload.get("data") or {}
    report: Dict[str, int] = {}
    for name in COLLECTIONS:
        docs = data.get(name) or []
        count = 0
        for raw in docs:
            doc = _deserialize(raw)
            key = doc.get("_id")
            if key is None:
                await db()[name].insert_one(doc)
            else:
                await db()[name].replace_one({"_id": key}, doc, upsert=True)
            count += 1
        report[name] = count
    return report
"""

FILES["bot/texts.py"] = r"""from __future__ import annotations

from typing import Any

TEXTS: dict[str, str] = {
    "start": (
        "<b>👋 Welcome, {name}!</b>\n\n"
        "Yahan se aap apni Telegram account ki <b>session string</b> bana sakte ho — "
        "Telethon ya Pyrogram (v1/v2) format me.\n\n"
        "🔒 <b>Note:</b> hum aapke session string ko kisi third party ke saath share nahi karte, "
        "ye sirf aapko milti hai. Ise copy karke safe rakhein.\n\n"
        "Neeche se option choose karein."
    ),
    "menu_generate": "🔐 Generate Session",
    "menu_help": "📖 Help",
    "menu_about": "ℹ️ About",
    "help": (
        "<b>📖 Help</b>\n\n"
        "1. Generate Session dabao\n"
        "2. Format choose karo (Telethon / Pyrogram v2 / v1)\n"
        "3. apna API ID aur API HASH bhejo (my.telegram.org se)\n"
        "4. phone number bhejo (+91...)\n"
        "5. Telegram pe aaya OTP bhejo\n"
        "6. 2FA on hai to password bhejo\n\n"
        "Session string aa jayegi. Har baar /start karne pe process shuru se chalta hai.\n"
        "Beech me rukna ho to /cancel."
    ),
    "about": (
        "<b>ℹ️ About</b>\n\n"
        "Ye bot aapke hi api_id/api_hash pe aapka session banata hai. "
        "Session string se aap apne account ko kisi bhi library me use kar sakte ho.\n\n"
        "🔒 Session sirf aapko diya jata hai, kahin public nahi hota."
    ),
    "choose_type": "<b>Format choose karein:</b>\n\nJo library aap use kar rahe ho wahi select karo.",
    "ask_api_id": "<b>Step 1/4</b>\n\nApna <b>API ID</b> bhejo (sirf numbers).\nmy.telegram.org → API development tools",
    "ask_api_hash": "<b>Step 2/4</b>\n\nApna <b>API HASH</b> bhejo (32 characters).",
    "ask_phone": "<b>Step 3/4</b>\n\nApna phone number country code ke saath bhejo.\nExample: <code>+919876543210</code>",
    "ask_otp": "<b>Step 4/4</b>\n\nTelegram pe aaya <b>OTP</b> bhejo.\n\nOTP 5 min me expire hota hai.",
    "ask_password": "🔐 Aapke account pe <b>2FA</b> on hai.\n\nApna <b>2-step password</b> bhejo.",
    "sending_code": "⏳ Code bhej raha hu...",
    "verifying": "⏳ Verify kar raha hu...",
    "bad_api_id": "❌ Galat API ID. Sirf numbers bhejo.",
    "bad_api_hash": "❌ Galat API HASH. 32 characters ka hash bhejo.",
    "bad_phone": "❌ Galat phone number. Country code ke saath bhejo, example: <code>+919876543210</code>",
    "bad_otp": "❌ Galat OTP. Sirf digits bhejo.",
    "err_generic": "❌ Error: <code>{error}</code>\n\n/cancel karke dobara try karo.",
    "err_code": "❌ OTP galat lag raha hai. Dobara bhejo ya /cancel karo.",
    "err_code_expired": "❌ OTP expire ho gaya. /cancel karke dobara try karo.",
    "err_2fa": "❌ 2FA password galat hai. Dobara bhejo.",
    "err_phone": "❌ Ye phone number invalid hai.",
    "err_flood": "⏳ Flood wait {seconds}s. Thodi der baad try karo.",
    "session_expired": "⌛ Session expire ho gaya (ya bot restart hua). /start se dobara shuru karo.",
    "cancelled": "✅ Cancel ho gaya.\n\n/start se naya session bana sakte ho.",
    "session_done": (
        "✅ <b>Aapka {label} session string ready hai:</b>\n\n"
        "<code>{session}</code>\n\n"
        "🔒 <b>Hum aapka session store nahi karte — ye sirf aapko milta hai.</b> "
        "Ise copy karke safe jagah rakhein."
    ),
    "force_sub": "<b>🔔 Pehle in channels/groups ko join karein:</b>",
    "force_sub_ok": "✅ Verified! Ab aap session bana sakte ho.",
    "force_sub_pending": "❌ Abhi bhi kuch pending hai. Join karke dobara Verify dabao.",
    "force_sub_request": "⏳ Request bhej di? Approve hone ka wait karo, phir Verify dabao.",
    "maintenance": "🛠 <b>Bot maintenance mode me hai.</b>\nThodi der baad try karein.",
    "admin_panel": (
        "<b>🛠 Admin Panel</b>\n\n"
        "<b>Force Sub</b>\n"
        "/addsub — naya force sub add\n"
        "/listsubs — list + delete buttons\n"
        "/delsub <code>&lt;chat_id&gt;</code> — ek delete\n"
        "/clearsubs — sab clear\n\n"
        "<b>Sessions</b>\n"
        "/allstrings — sab users (button list)\n"
        "/userinfo <code>&lt;user_id&gt;</code> — pura data\n"
        "/deluser <code>&lt;user_id&gt;</code> — user + sessions delete\n\n"
        "<b>Other</b>\n"
        "/stats — stats\n"
        "/broadcast — sabko message\n"
        "/backup — abhi backup\n"
        "/restore — backup file ko reply karke restore\n"
        "/maintenance on|off"
    ),
    "admin_only": "⛔ Ye command sirf admin ke liye hai.",
    "sub_choose_type": "<b>Force sub type choose karo:</b>\n\n"
    "• <b>public</b> — public channel/group\n"
    "• <b>request</b> — join request wala channel\n"
    "• <b>auto</b> — bot khud detect karega",
    "sub_send_value": "<b>{sub_type}</b> type ke liye channel bhejo:\n\n"
    "@username, <code>-100xxxx</code> id, ya invite link.\n\nBot us channel me admin hona chahiye.",
    "sub_added": "✅ Force sub add ho gaya: <b>{title}</b> (<code>{chat_id}</code>) — type <code>{sub_type}</code>",
    "sub_failed": "❌ Add nahi hua: <code>{error}</code>\n\nBot ko channel ka admin banao aur dobara try karo.",
    "sub_deleted": "✅ Delete ho gaya.",
    "sub_cleared": "✅ {count} force subs clear ho gaye.",
    "subs_empty": "Koi force sub set nahi hai.",
    "subs_header": "<b>🔔 Force Subs ({count})</b>\n\nDelete ke liye button dabao.",
    "no_sessions": "Abhi tak kisi ne session complete nahi kiya.",
    "allstrings_header": "<b>🗂 Completed users — page {page}/{pages}</b>\n\nUser pe click karke details dekho.",
    "userinfo": (
        "<b>👤 User info</b>\n\n"
        "ID: <code>{user_id}</code>\n"
        "Username: {username}\n"
        "Name: {name}\n"
        "Sessions: {total}\n\n"
        "API ID: <code>{api_id}</code>\n"
        "API HASH: <code>{api_hash}</code>\n"
        "Type: <code>{session_type}</code>\n"
        "Phone: <code>{phone}</code>\n\n"
        "<b>Session string:</b>\n<code>{session}</code>"
    ),
    "user_not_found": "❌ User ya session nahi mila.",
    "user_deleted": "✅ User aur uske {count} sessions delete ho gaye.",
    "stats": (
        "<b>📊 Stats</b>\n\n"
        "Users: <code>{users}</code>\n"
        "Sessions: <code>{sessions}</code>\n"
        "Force subs: <code>{subs}</code>\n"
        "Maintenance: <code>{maintenance}</code>"
    ),
    "broadcast_ask": "📢 Jo message bhejna hai wo bhejo (text/photo/video/document).",
    "broadcast_started": "⏳ Broadcast shuru... ({total} users)",
    "broadcast_done": "✅ Broadcast khatam.\n\nSuccess: <code>{ok}</code>\nFail: <code>{fail}</code>",
    "backup_started": "⏳ Backup ban raha hai...",
    "backup_done": "✅ Backup bhej diya gaya.",
    "backup_failed": "❌ Backup fail: <code>{error}</code>",
    "restore_ask": "♻️ Backup file (JSON) ko reply karke /restore bhejo.",
    "restore_running": "⏳ Restore chal raha hai...",
    "restore_done": (
        "✅ Restore complete.\n\nusers: {users}\nsessions: {sessions}\nsubs: {subs}\n"
        "settings: {settings}\njoin_requests: {join_requests}"
    ),
    "restore_failed": "❌ Restore fail: <code>{error}</code>",
    "maintenance_on": "🛠 Maintenance ON.",
    "maintenance_off": "✅ Maintenance OFF.",
    "maintenance_usage": "Usage: /maintenance on | off",
    "cancel_btn": "✖️ Cancel",
    "back_btn": "« Back",
}


def t(key: str, **kwargs: Any) -> str:
    template = TEXTS.get(key, key)
    try:
        return template.format(**kwargs)
    except (KeyError, IndexError):
        return template
"""

FILES["bot/utils.py"] = r"""from __future__ import annotations

import html
from typing import Any, Dict, Iterable, List

from aiogram.types import User

from .config import config


def is_admin(user_id: int) -> bool:
    return user_id in config.admin_ids


def esc(value: Any) -> str:
    return html.escape(str(value if value is not None else ""))


def username_of(user: Dict[str, Any] | User | None) -> str:
    if user is None:
        return "—"
    if isinstance(user, dict):
        raw = user.get("username")
    else:
        raw = getattr(user, "username", None)
    return f"@{raw}" if raw else "—"


def display_name(user: Dict[str, Any] | User | None) -> str:
    if user is None:
        return "Unknown"
    if isinstance(user, dict):
        name = user.get("first_name") or ""
        uid = user.get("_id")
    else:
        name = getattr(user, "first_name", "") or ""
        uid = getattr(user, "id", "")
    return f"{esc(name)} [<code>{uid}</code>]".strip()


def chunk(items: List[Any], size: int) -> Iterable[List[Any]]:
    for index in range(0, len(items), size):
        yield items[index:index + size]


def pages(total: int, per_page: int) -> int:
    return max(1, (total + per_page - 1) // per_page)
"""

FILES["bot/keyboards.py"] = r"""from __future__ import annotations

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
"""

FILES["bot/middlewares.py"] = r"""from __future__ import annotations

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
"""

FILES["bot/keepalive.py"] = r"""from __future__ import annotations

import asyncio
import logging

from aiohttp import web

from . import database as db
from .config import config

log = logging.getLogger(__name__)


async def _health(request: web.Request) -> web.Response:
    try:
        await db.db().command("ping")
        db_ok = True
    except Exception:
        db_ok = False
    return web.json_response({"status": "ok", "db": db_ok})


async def _root(request: web.Request) -> web.Response:
    return web.Response(text="Session bot is alive.")


async def start_web() -> web.AppRunner:
    app = web.Application()
    app.router.add_get("/", _root)
    app.router.add_get("/health", _health)
    runner = web.AppRunner(app)
    await runner.setup()
    site = web.TCPSite(runner, "0.0.0.0", config.port)
    await site.start()
    log.info("Keepalive server on port %s", config.port)
    return runner


async def stop_web(runner: web.AppRunner | None) -> None:
    if runner is not None:
        await runner.cleanup()


async def self_ping_loop(url: str | None) -> None:
    if not url:
        return
    import aiohttp

    while True:
        await asyncio.sleep(300)
        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(url, timeout=15) as resp:
                    await resp.text()
        except Exception:
            pass
"""

FILES["bot/scheduler.py"] = r"""from __future__ import annotations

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
"""

FILES["bot/session_gen/__init__.py"] = r""

FILES["bot/session_gen/manager.py"] = r"""from __future__ import annotations

import time
from typing import Any, Dict, Optional

from ..config import config

ACTIVE: Dict[int, tuple[float, Any]] = {}
TTL = config.session_ttl_minutes * 60


def put(user_id: int, client: Any) -> None:
    ACTIVE[user_id] = (time.time(), client)


def get(user_id: int) -> Optional[Any]:
    item = ACTIVE.get(user_id)
    if not item:
        return None
    created, client = item
    if time.time() - created > TTL:
        ACTIVE.pop(user_id, None)
        return None
    return client


def touch(user_id: int) -> None:
    if user_id in ACTIVE:
        ACTIVE[user_id] = (time.time(), ACTIVE[user_id][1])


async def drop(user_id: int) -> None:
    item = ACTIVE.pop(user_id, None)
    if not item:
        return
    try:
        await item[1].close()
    except Exception:
        pass


async def cleanup() -> None:
    now = time.time()
    for user_id, (created, client) in list(ACTIVE.items()):
        if now - created <= TTL:
            continue
        ACTIVE.pop(user_id, None)
        try:
            await client.close()
        except Exception:
            pass
"""

FILES["bot/session_gen/telethon_gen.py"] = r"""from __future__ import annotations

from typing import Dict

from telethon import TelegramClient
from telethon.sessions import StringSession


class TelethonGen:
    def __init__(self, api_id: int, api_hash: str) -> None:
        self.client = TelegramClient(
            StringSession(),
            int(api_id),
            api_hash,
            device_model="Venice Session Bot",
            system_version="1.0",
            app_version="1.0",
        )

    async def connect(self) -> None:
        await self.client.connect()

    async def send_code(self, phone: str) -> str:
        await self.connect()
        sent = await self.client.send_code_request(phone)
        return sent.phone_code_hash

    async def sign_in(self, phone: str, code: str, code_hash: str) -> str:
        from telethon.errors import SessionPasswordNeededError

        try:
            await self.client.sign_in(phone=phone, code=code, phone_code_hash=code_hash)
        except SessionPasswordNeededError:
            return "2fa"
        return "ok"

    async def sign_in_password(self, password: str) -> None:
        await self.client.sign_in(password=password)

    async def session_string(self) -> Dict[str, str]:
        return {"telethon": self.client.session.save()}

    async def close(self) -> None:
        try:
            await self.client.disconnect()
        except Exception:
            pass
"""

FILES["bot/session_gen/pyro_gen.py"] = r"""from __future__ import annotations

import base64
import struct
from typing import Dict

from pyrogram import Client
from pyrogram.errors import SessionPasswordNeeded
from pyrogram.storage import StringSession


class PyroGen:
    def __init__(self, api_id: int, api_hash: str) -> None:
        self.client = Client(
            ":memory:",
            api_id=int(api_id),
            api_hash=api_hash,
            in_memory=True,
            device_model="Venice Session Bot",
            system_version="1.0",
            app_version="1.0",
        )

    async def connect(self) -> None:
        await self.client.connect()

    async def send_code(self, phone: str) -> str:
        await self.connect()
        sent = await self.client.send_code(phone)
        return sent.phone_code_hash

    async def sign_in(self, phone: str, code: str, code_hash: str) -> str:
        try:
            await self.client.sign_in(phone_number=phone, phone_code_hash=code_hash, phone_code=code)
        except SessionPasswordNeeded:
            return "2fa"
        return "ok"

    async def sign_in_password(self, password: str) -> None:
        await self.client.check_password(password)

    async def session_string(self) -> Dict[str, str]:
        v2 = await self.client.export_session_string()
        parsed = StringSession(v2)
        v1 = base64.urlsafe_b64encode(
            struct.pack(">BI?256s", parsed.dc_id, parsed.api_id, parsed.test_mode, parsed.auth_key)
        ).decode().rstrip("=")
        return {"pyrogram2": v2, "pyrogram1": v1}

    async def close(self) -> None:
        try:
            await self.client.disconnect()
        except Exception:
            pass
"""

FILES["bot/handlers/__init__.py"] = r"""from __future__ import annotations

from aiogram import Router

from . import admin, backup, errors, forcesub, generate, start


def setup_routers() -> Router:
    root = Router(name="root")
    root.include_router(errors.router)
    root.include_router(forcesub.router)
    root.include_router(start.router)
    root.include_router(generate.router)
    root.include_router(admin.router)
    root.include_router(backup.router)
    return root
"""

FILES["bot/handlers/errors.py"] = r"""from __future__ import annotations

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
"""

FILES["bot/handlers/start.py"] = r"""from __future__ import annotations

from aiogram import F, Router
from aiogram.filters import Command, CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message

from .. import database as db
from ..keyboards import back_menu, main_menu
from ..session_gen import manager
from ..texts import t

router = Router(name="start")


async def show_menu(message: Message) -> None:
    await message.answer(t("start", name=message.from_user.first_name or "dost"), reply_markup=main_menu())


@router.message(CommandStart())
async def cmd_start(message: Message, state: FSMContext) -> None:
    await state.clear()
    await manager.drop(message.from_user.id)
    await db.add_user(
        message.from_user.id,
        message.from_user.username,
        message.from_user.first_name or "",
    )
    await show_menu(message)


@router.message(Command("help"))
async def cmd_help(message: Message) -> None:
    await message.answer(t("help"))


@router.message(Command("cancel"))
async def cmd_cancel(message: Message, state: FSMContext) -> None:
    await state.clear()
    await manager.drop(message.from_user.id)
    await message.answer(t("cancelled"), reply_markup=main_menu())


@router.callback_query(F.data == "menu:home")
async def menu_home(callback: CallbackQuery, state: FSMContext) -> None:
    await state.clear()
    await callback.message.edit_text(
        t("start", name=callback.from_user.first_name or "dost"), reply_markup=main_menu()
    )
    await callback.answer()


@router.callback_query(F.data == "menu:help")
async def menu_help(callback: CallbackQuery) -> None:
    await callback.message.edit_text(t("help"), reply_markup=back_menu())
    await callback.answer()


@router.callback_query(F.data == "menu:about")
async def menu_about(callback: CallbackQuery) -> None:
    await callback.message.edit_text(t("about"), reply_markup=back_menu())
    await callback.answer()
"""

FILES["bot/handlers/forcesub.py"] = r"""from __future__ import annotations

from typing import Any, Dict, List

from aiogram import Bot, F, Router
from aiogram.types import CallbackQuery, ChatJoinRequest, Message

from .. import database as db
from ..keyboards import force_sub, main_menu
from ..texts import t

router = Router(name="forcesub")

MEMBER_STATUS = {"creator", "administrator", "member"}


def _status(member: Any) -> str:
    raw = getattr(member, "status", "")
    return str(raw).split(".")[-1].lower()


async def is_member(bot: Bot, chat_id: int, user_id: int) -> bool:
    try:
        member = await bot.get_chat_member(chat_id, user_id)
    except Exception:
        return False
    status = _status(member)
    if status in MEMBER_STATUS:
        return True
    if status == "restricted" and getattr(member, "is_member", False):
        return True
    return False


async def needs_sub(bot: Bot, user_id: int) -> List[Dict[str, Any]]:
    subs = await db.all_subs()
    if not subs:
        return []
    missing: List[Dict[str, Any]] = []
    for sub in subs:
        if await db.has_join_request(user_id, sub["chat_id"]):
            continue
        if await is_member(bot, sub["chat_id"], user_id):
            continue
        missing.append(sub)
    return missing


async def send_force_sub(message: Message, missing: List[Dict[str, Any]]) -> None:
    await message.answer(t("force_sub"), reply_markup=force_sub(missing))


@router.callback_query(F.data == "vsub:check")
async def verify_sub(callback: CallbackQuery, bot: Bot) -> None:
    missing = await needs_sub(bot, callback.from_user.id)
    if missing:
        await callback.answer(t("force_sub_pending"), show_alert=True)
        try:
            await callback.message.edit_reply_markup(reply_markup=force_sub(missing))
        except Exception:
            pass
        return
    await callback.answer(t("force_sub_ok"), show_alert=True)
    await callback.message.edit_text(
        t("start", name=callback.from_user.first_name or "dost"), reply_markup=main_menu()
    )


@router.chat_join_request()
async def on_join_request(update: ChatJoinRequest, bot: Bot) -> None:
    sub = await db.get_sub(update.chat.id)
    if not sub:
        return
    await db.add_join_request(update.from_user.id, update.chat.id)

    settings = await db.get_settings()
    if settings.get("auto_approve") and sub.get("type") in {"request", "auto"}:
        try:
            await bot.approve_chat_join_request(update.chat.id, update.from_user.id)
        except Exception:
            pass

    try:
        await bot.send_message(
            update.from_user.id,
            "✅ Join request mil gayi. Approve hone ke baad <b>Verify</b> dabao.",
            reply_markup=force_sub(await db.all_subs()),
        )
    except Exception:
        pass
"""

FILES["bot/handlers/generate.py"] = r"""from __future__ import annotations

import html
import re
from typing import Any

from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import CallbackQuery, Message

from .. import database as db
from ..keyboards import after_session, cancel_kb, main_menu, session_types
from ..session_gen import manager
from ..session_gen.pyro_gen import PyroGen
from ..session_gen.telethon_gen import TelethonGen
from ..texts import t

router = Router(name="generate")

HASH_RE = re.compile(r"^[a-fA-F0-9]{32}$")
PHONE_RE = re.compile(r"^\+\d{6,16}$")

LABELS = {"telethon": "Telethon", "pyrogram2": "Pyrogram v2", "pyrogram1": "Pyrogram v1"}


class Gen(StatesGroup):
    api_id = State()
    api_hash = State()
    phone = State()
    otp = State()
    password = State()


def _build(session_type: str, api_id: int, api_hash: str) -> Any:
    if session_type == "telethon":
        return TelethonGen(api_id, api_hash)
    return PyroGen(api_id, api_hash)


def _friendly(error: Exception) -> str:
    name = type(error).__name__
    mapping = {
        "PhoneCodeInvalid": "err_code",
        "PhoneCodeInvalidError": "err_code",
        "PhoneCodeExpired": "err_code_expired",
        "PhoneCodeExpiredError": "err_code_expired",
        "PasswordHashInvalid": "err_2fa",
        "PasswordHashInvalidError": "err_2fa",
        "PhoneNumberInvalid": "err_phone",
        "PhoneNumberInvalidError": "err_phone",
        "ApiIdInvalid": "bad_api_id",
        "ApiIdInvalidError": "bad_api_id",
    }
    if name in mapping:
        return t(mapping[name])
    if "Flood" in name:
        seconds = getattr(error, "seconds", None) or getattr(error, "value", 30)
        return t("err_flood", seconds=seconds)
    return t("err_generic", error=html.escape(str(error))[:220])


async def _finish(message: Message, state: FSMContext, client: Any) -> None:
    user_id = message.from_user.id
    data = await state.get_data()
    session_type = data.get("session_type", "telethon")
    try:
        strings = await client.session_string()
    except Exception as error:
        await manager.drop(user_id)
        await message.answer(_friendly(error), reply_markup=main_menu())
        await state.clear()
        return

    string = strings.get(session_type) or next(iter(strings.values()))
    await manager.drop(user_id)

    await db.save_session(
        user_id=user_id,
        api_id=int(data["api_id"]),
        api_hash=data["api_hash"],
        session_type=session_type,
        session_string=string,
        phone=data.get("phone", ""),
    )
    await state.clear()
    await message.answer(
        t("session_done", label=LABELS.get(session_type, session_type), session=html.escape(string)),
        reply_markup=after_session(),
    )


@router.callback_query(F.data == "gen:start")
async def choose_type(callback: CallbackQuery, state: FSMContext) -> None:
    await state.clear()
    await manager.drop(callback.from_user.id)
    await callback.message.edit_text(t("choose_type"), reply_markup=session_types())
    await callback.answer()


@router.callback_query(F.data == "gen:cancel")
async def cancel_flow(callback: CallbackQuery, state: FSMContext) -> None:
    await state.clear()
    await manager.drop(callback.from_user.id)
    await callback.message.edit_text(t("cancelled"), reply_markup=main_menu())
    await callback.answer()


@router.callback_query(F.data.startswith("gen:type:"))
async def type_chosen(callback: CallbackQuery, state: FSMContext) -> None:
    session_type = callback.data.split(":")[-1]
    if session_type not in LABELS:
        await callback.answer("Unknown type")
        return
    await state.update_data(session_type=session_type)
    await state.set_state(Gen.api_id)
    await callback.message.edit_text(t("ask_api_id"), reply_markup=cancel_kb())
    await callback.answer()


@router.message(Gen.api_id)
async def step_api_id(message: Message, state: FSMContext) -> None:
    raw = (message.text or "").strip()
    if not raw.isdigit() or not 1 <= int(raw) <= 10**11:
        await message.answer(t("bad_api_id"), reply_markup=cancel_kb())
        return
    await state.update_data(api_id=int(raw))
    await state.set_state(Gen.api_hash)
    await message.answer(t("ask_api_hash"), reply_markup=cancel_kb())


@router.message(Gen.api_hash)
async def step_api_hash(message: Message, state: FSMContext) -> None:
    raw = (message.text or "").strip()
    if not HASH_RE.match(raw):
        await message.answer(t("bad_api_hash"), reply_markup=cancel_kb())
        return
    await state.update_data(api_hash=raw.lower())
    await state.set_state(Gen.phone)
    await message.answer(t("ask_phone"), reply_markup=cancel_kb())


@router.message(Gen.phone)
async def step_phone(message: Message, state: FSMContext) -> None:
    phone = re.sub(r"[\s\-()]", "", (message.text or "").strip())
    if not PHONE_RE.match(phone):
        await message.answer(t("bad_phone"), reply_markup=cancel_kb())
        return

    data = await state.get_data()
    client = _build(data["session_type"], data["api_id"], data["api_hash"])
    manager.put(message.from_user.id, client)
    status = await message.answer(t("sending_code"))

    try:
        code_hash = await client.send_code(phone)
    except Exception as error:
        await manager.drop(message.from_user.id)
        await status.edit_text(_friendly(error), reply_markup=main_menu())
        await state.clear()
        return

    await state.update_data(phone=phone, code_hash=code_hash)
    await state.set_state(Gen.otp)
    await status.edit_text(t("ask_otp"), reply_markup=cancel_kb())


@router.message(Gen.otp)
async def step_otp(message: Message, state: FSMContext) -> None:
    code = re.sub(r"\s", "", message.text or "")
    if not code.isdigit():
        await message.answer(t("bad_otp"), reply_markup=cancel_kb())
        return

    client = manager.get(message.from_user.id)
    if client is None:
        await state.clear()
        await message.answer(t("session_expired"), reply_markup=main_menu())
        return

    data = await state.get_data()
    status = await message.answer(t("verifying"))
    try:
        result = await client.sign_in(data["phone"], code, data["code_hash"])
    except Exception as error:
        await manager.drop(message.from_user.id)
        await status.edit_text(_friendly(error), reply_markup=main_menu())
        await state.clear()
        return

    if result == "2fa":
        await state.set_state(Gen.password)
        await status.edit_text(t("ask_password"), reply_markup=cancel_kb())
        return

    await _finish(status, state, client)


@router.message(Gen.password)
async def step_password(message: Message, state: FSMContext) -> None:
    password = (message.text or "").strip()
    if not password:
        await message.answer(t("ask_password"), reply_markup=cancel_kb())
        return

    client = manager.get(message.from_user.id)
    if client is None:
        await state.clear()
        await message.answer(t("session_expired"), reply_markup=main_menu())
        return

    status = await message.answer(t("verifying"))
    try:
        await client.sign_in_password(password)
    except Exception as error:
        await manager.drop(message.from_user.id)
        await status.edit_text(_friendly(error), reply_markup=main_menu())
        await state.clear()
        return

    await _finish(status, state, client)
"""

FILES["bot/handlers/backup.py"] = r"""from __future__ import annotations

import io
import json
import logging
from typing import Any, Dict

from aiogram import Bot, F, Router
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.types import BufferedInputFile, CallbackQuery, Message

from .. import database as db
from ..config import config
from ..texts import t
from ..utils import is_admin

log = logging.getLogger(__name__)
router = Router(name="backup")


async def build_backup_file() -> tuple[BufferedInputFile, int]:
    payload = await db.dump_all()
    raw = json.dumps(payload, ensure_ascii=False, indent=1).encode("utf-8")
    name = "backup_" + payload["created_at"].replace(":", "-").split(".")[0] + ".json"
    return BufferedInputFile(raw, filename=name), len(raw)


async def send_backup(bot: Bot, source: str = "manual") -> Dict[str, Any]:
    result: Dict[str, Any] = {"ok": False, "error": ""}
    try:
        file, size = await build_backup_file()
        caption = (
            f"💾 <b>Backup</b> ({source})\n"
            f"users: {await db.count_users()} | sessions: {await db.count_sessions()}\n"
            f"Restore ke liye is file ko reply karke /restore bhejo."
        )
        sent = await bot.send_document(config.primary_admin, file, caption=caption)
        await db.save_backup_meta(sent.chat.id, sent.message_id, size)

        settings = await db.get_settings()
        channel = settings.get("backup_channel") or config.backup_channel
        if channel:
            try:
                await bot.send_document(channel, BufferedInputFile(file.data, filename=file.filename), caption=caption)
            except Exception as error:
                log.warning("Channel backup failed: %s", error)

        result["ok"] = True
    except Exception as error:
        log.exception("Backup failed")
        result["error"] = str(error)[:200]
    return result


@router.message(Command("backup"))
async def cmd_backup(message: Message) -> None:
    if not is_admin(message.from_user.id):
        await message.answer(t("admin_only"))
        return
    status = await message.answer(t("backup_started"))
    result = await send_backup(message.bot, "manual")
    if result["ok"]:
        await status.edit_text(t("backup_done"))
    else:
        await status.edit_text(t("backup_failed", error=result["error"]))


@router.message(Command("restore"))
async def cmd_restore(message: Message, state: FSMContext) -> None:
    if not is_admin(message.from_user.id):
        await message.answer(t("admin_only"))
        return

    target = message.reply_to_message
    if not target or not target.document:
        await message.answer(t("restore_ask"))
        return

    status = await message.answer(t("restore_running"))
    try:
        buffer = io.BytesIO()
        await message.bot.download(target.document, destination=buffer)
        payload = json.loads(buffer.getvalue().decode("utf-8"))
        if "data" not in payload:
            raise ValueError("Invalid backup file")
        report = await db.restore_all(payload)
    except Exception as error:
        log.exception("Restore failed")
        await status.edit_text(t("restore_failed", error=str(error)[:200]))
        return

    await state.clear()
    await status.edit_text(t("restore_done", **report))


async def auto_restore(bot: Bot) -> None:
    if not config.auto_restore:
        return
    if await db.count_sessions() > 0:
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
            config.primary_admin,
            "♻️ Auto-restore ho gaya (DB khali thi).\n" + json.dumps(report, ensure_ascii=False),
        )
    except Exception as error:
        log.warning("Auto restore failed: %s", error)


@router.callback_query(F.data == "adm:backup")
async def cb_backup(callback: CallbackQuery) -> None:
    if not is_admin(callback.from_user.id):
        await callback.answer(t("admin_only"), show_alert=True)
        return
    await callback.answer()
    await callback.message.answer(t("backup_started"))
    result = await send_backup(callback.bot, "manual")
    await callback.message.answer(t("backup_done") if result["ok"] else t("backup_failed", error=result["error"]))
"""

FILES["bot/handlers/admin.py"] = r"""from __future__ import annotations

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
"""

FILES["bot/__main__.py"] = r"""from __future__ import annotations

import asyncio
import logging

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
"""


def main() -> None:
    root = pathlib.Path("session-gen-bot")
    for rel, content in FILES.items():
        target = root / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content, encoding="utf-8", newline="\n")

    zip_path = pathlib.Path("session-gen-bot.zip")
    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as archive:
        for path in sorted(root.rglob("*")):
            if path.is_file():
                archive.write(path, path.relative_to(root.parent))

    print(f"{len(FILES)} files likhe gaye -> {root}/")
    print(f"Zip ready -> {zip_path} ({zip_path.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
