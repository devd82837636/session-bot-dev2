from __future__ import annotations

import asyncio
import base64
import struct
from typing import Dict

from pyrogram import Client
from pyrogram.errors import SessionPasswordNeeded

V2_FORMAT = ">BI?256sQ?"
V1_FORMAT = ">B?256sI?"
TIMEOUT = 60


class PyroGen:
    def __init__(self, api_id: int, api_hash: str) -> None:
        self.client = Client(
            name=":memory:",
            api_id=int(api_id),
            api_hash=api_hash,
            in_memory=True,
            device_model="Venice Session Bot",
            system_version="1.0",
            app_version="1.0",
            sleep_threshold=15,
        )

    async def connect(self) -> None:
        await asyncio.wait_for(self.client.connect(), TIMEOUT)

    async def send_code(self, phone: str) -> str:
        await self.connect()
        sent = await asyncio.wait_for(self.client.send_code(phone), TIMEOUT)
        return sent.phone_code_hash

    async def resend_code(self, phone: str) -> str:
        sent = await asyncio.wait_for(self.client.resend_code(phone, None), TIMEOUT)
        return sent.phone_code_hash

    async def sign_in(self, phone: str, code: str, code_hash: str) -> str:
        try:
            await asyncio.wait_for(
                self.client.sign_in(phone_number=phone, phone_code_hash=code_hash, phone_code=code),
                TIMEOUT,
            )
        except SessionPasswordNeeded:
            return "2fa"
        return "ok"

    async def sign_in_password(self, password: str) -> None:
        await asyncio.wait_for(self.client.check_password(password), TIMEOUT)

    async def session_string(self) -> Dict[str, str]:
        v2 = await asyncio.wait_for(self.client.export_session_string(), TIMEOUT)
        raw = base64.urlsafe_b64decode(v2 + "=" * (-len(v2) % 4))
        dc_id, api_id, test_mode, auth_key, user_id, is_bot = struct.unpack(V2_FORMAT, raw)
        if not auth_key:
            raise RuntimeError("Auth key missing — login adhoora hai, dobara try karo.")
        v1 = base64.urlsafe_b64encode(
            struct.pack(V1_FORMAT, dc_id, test_mode, auth_key, user_id, is_bot)
        ).decode().rstrip("=")
        return {"pyrogram2": v2, "pyrogram1": v1}

    async def close(self) -> None:
        try:
            await self.client.disconnect()
        except Exception:
            pass
