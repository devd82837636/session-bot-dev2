from __future__ import annotations

import os
from dataclasses import dataclass, field
from typing import List

from dotenv import load_dotenv

load_dotenv()

VERSION = "2.1.0"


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
    digest_hour: int = int((os.getenv("DIGEST_HOUR") or "9").strip() or 9)
    digest_minute: int = int((os.getenv("DIGEST_MINUTE") or "0").strip() or 0)
    session_ttl_minutes: int = int((os.getenv("SESSION_TTL_MINUTES") or "25").strip() or 25)
    webhook_url: str = (os.getenv("WEBHOOK_URL") or "").strip().rstrip("/")
    webhook_secret: str = (os.getenv("WEBHOOK_SECRET") or "change-me-secret").strip()
    default_lang: str = (os.getenv("DEFAULT_LANG") or "en").strip()
    log_level: str = (os.getenv("LOG_LEVEL") or "INFO").strip().upper()
    sentry_dsn: str = (os.getenv("SENTRY_DSN") or "").strip()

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
