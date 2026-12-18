from __future__ import annotations

from aiogram import Router

from . import admin, backup, errors, forcesub, generate, mysessions, referral, start, status


def setup_routers() -> Router:
    root = Router(name="root")
    root.include_router(errors.router)
    root.include_router(forcesub.router)
    root.include_router(start.router)
    root.include_router(status.router)
    root.include_router(referral.router)
    root.include_router(mysessions.router)
    root.include_router(generate.router)
    root.include_router(admin.router)
    root.include_router(backup.router)
    return root
