from __future__ import annotations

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
