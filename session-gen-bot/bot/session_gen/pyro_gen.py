from __future__ import annotations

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
