from aiogram import Router
from aiogram.filters import CommandStart
from aiogram.types import Message
from niche_config import BUSINESS_NAME, BUSINESS_DESCRIPTION, WELCOME_EMOJI, TEXTS, MENU_BUTTONS, ABOUT_TEXT
from keyboards.keyboards import main_menu_kb

router = Router()


@router.message(CommandStart())
async def cmd_start(message: Message):
    text = (
        f"{WELCOME_EMOJI} <b>{BUSINESS_NAME}</b>\n\n"
        f"{BUSINESS_DESCRIPTION}\n\n"
        f"{TEXTS['main_menu']}"
    )
    await message.answer(text, reply_markup=main_menu_kb())


@router.message(lambda m: m.text == MENU_BUTTONS["about"])
async def cmd_about(message: Message):
    text = ABOUT_TEXT.format(
        name=BUSINESS_NAME,
        description=BUSINESS_DESCRIPTION,
    )
    await message.answer(text)
