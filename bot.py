import asyncio
import os
import logging
import sys

from dotenv import load_dotenv

# Загружаем настройки из .env до импорта базы данных
load_dotenv()

from aiogram import Bot, Dispatcher, Router
from aiogram.filters import CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.types import Message
from sqlalchemy import text

from keyboards import MENU_TEXTS, ORDERS, PROFILE, SUPPORT, main_menu
from admin import router as admin_router, is_admin
from catalog import router as catalog_router
from cart import router as cart_router
from database import engine
from init_db import init_db


# Настройка журнала (stdout, чтобы Railway не помечал всё как ошибки)
logging.basicConfig(level=logging.INFO, stream=sys.stdout)

# Токен Telegram-бота
TOKEN = os.getenv("BOT_TOKEN")

# Ключ блокировки в PostgreSQL: опрашивает Telegram только один экземпляр
POLLING_LOCK = 5054139349

start_router = Router()
menu_router = Router()


# Команда /start
@start_router.message(CommandStart())
async def start_handler(message: Message, state: FSMContext):
    await state.clear()
    await message.answer(
        "🛍 Добро пожаловать в IBROHIM SHOP!\n\n"
        "Выберите нужный раздел:",
        reply_markup=main_menu(
            message.chat.type == "private" and is_admin(message.from_user.id)
        )
    )


# Обработка остальных разделов меню
@menu_router.message()
async def menu_handler(message: Message):

    if message.text == ORDERS:
        await message.answer(
            "📦 История ваших заказов пока находится в разработке."
        )

    elif message.text == PROFILE:
        await message.answer(
            "👤 Раздел профиля пока находится в разработке."
        )

    elif message.text == SUPPORT:
        await message.answer(
            "☎️ Поддержка IBROHIM SHOP."
        )

    elif message.text and message.text.startswith("/admin"):
        await message.answer("⛔ Панель доступна только владельцу магазина.")


# Кнопка меню прерывает незаконченное добавление или изменение товара
async def reset_state_on_menu(handler, event: Message, data):
    if event.text in MENU_TEXTS:
        await data["state"].clear()
        data["raw_state"] = None
    return await handler(event, data)


# Создание диспетчера
def create_dispatcher():
    dp = Dispatcher()
    dp.message.outer_middleware(reset_state_on_menu)
    # Порядок важен: общий обработчик меню должен быть последним
    dp.include_routers(
        start_router, admin_router, catalog_router, cart_router, menu_router
    )
    return dp


# Запуск бота
async def main():

    if not TOKEN:
        raise RuntimeError(
            "BOT_TOKEN не найден. Проверь настройки .env"
        )

    bot = Bot(token=TOKEN)
    dp = create_dispatcher()

    try:
        if engine is None:
            logging.warning("DATABASE_URL не задан: каталог и панель недоступны")
            await dp.start_polling(bot)
            return

        await init_db()
        async with engine.connect() as lock:
            await lock.execute(
                text("SELECT pg_advisory_lock(:key)"), {"key": POLLING_LOCK}
            )
            await lock.commit()
            try:
                await dp.start_polling(bot)
            finally:
                await lock.execute(
                    text("SELECT pg_advisory_unlock(:key)"), {"key": POLLING_LOCK}
                )
                await lock.commit()
    finally:
        await bot.session.close()
        if engine is not None:
            await engine.dispose()


if __name__ == "__main__":
    asyncio.run(main())
