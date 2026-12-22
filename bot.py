import asyncio
import os
import logging

from aiogram import Bot, Dispatcher
from aiogram.filters import CommandStart
from aiogram.types import Message

from dotenv import load_dotenv
from keyboards import main_menu
from catalog import router as catalog_router
from cart import router as cart_router

load_dotenv()

TOKEN = os.getenv("BOT_TOKEN")

logging.basicConfig(level=logging.INFO)

dp = Dispatcher()
dp.include_router(catalog_router)
dp.include_router(cart_router)


@dp.message(CommandStart())
async def start_handler(message: Message):
    await message.answer(
        "🛍 Добро пожаловать в IBROHIM SHOP!\n\n"
        "Выберите нужный раздел:",
        reply_markup=main_menu()
    )


@dp.message()
async def menu_handler(message: Message):
    if message.text == "🛍 Каталог товаров":
        await message.answer("🛍 Каталог товаров скоро откроется!")
    elif message.text == "🛒 Моя корзина":
        await message.answer("🛒 Ваша корзина пока пуста.")
    elif message.text == "📦 Мои заказы":
        await message.answer("📦 У вас пока нет заказов.")
    elif message.text == "👤 Мой профиль":
        await message.answer("👤 Ваш профиль будет доступен скоро.")
    elif message.text == "☎️ Поддержка":
        await message.answer("☎️ Поддержка IBROHIM SHOP.")


async def main():
    if not TOKEN:
        raise RuntimeError("BOT_TOKEN не найден")

    bot = Bot(token=TOKEN)
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
