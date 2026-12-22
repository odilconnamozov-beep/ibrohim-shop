
import asyncio
 import os
import logging

from dotenv import load_dotenv

# Загружаем настройки из .env до импорта базы данных
load_dotenv()

from aiogram import Bot, Dispatcher
from aiogram.filters import CommandStart
from aiogram.types import Message

from keyboards import main_menu
from catalog import router as catalog_router
from cart import router as cart_router


# Настройка журнала
logging.basicConfig(level=logging.INFO)

# Токен Telegram-бота
TOKEN = os.getenv("BOT_TOKEN")

# Создание диспетчера
dp = Dispatcher()

# Подключение обработчиков
dp.include_router(catalog_router)
dp.include_router(cart_router)


# Команда /start
@dp.message(CommandStart())
async def start_handler(message: Message):
    await message.answer(
        "🛍 Добро пожаловать в IBROHIM SHOP!\n\n"
        "Выберите нужный раздел:",
        reply_markup=main_menu()
    )


# Обработка остальных разделов меню
@dp.message()
async def menu_handler(message: Message):

    if message.text == "📦 Мои заказы":
        await message.answer(
            "📦 История ваших заказов пока находится в разработке."
        )

    elif message.text == "👤 Мой профиль":
        await message.answer(
            "👤 Раздел профиля пока находится в разработке."
        )

    elif message.text == "☎️ Поддержка":
        await message.answer(
            "☎️ Поддержка IBROHIM SHOP."
        )


# Запуск бота
async def main():

    if not TOKEN:
        raise RuntimeError(
            "BOT_TOKEN не найден. Проверь настройки .env"
        )

    bot = Bot(token=TOKEN)

    try:
        await dp.start_polling(bot)
    finally:
        await bot.session.close()


if __name__ == "__main__":
    asyncio.run(main())
