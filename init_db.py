import asyncio
import os

from dotenv import load_dotenv

load_dotenv()

from database import (
    AsyncSessionLocal,
    ShopSettings,
    create_tables,
    engine,
)


INITIAL_OWNER_ID = 5054139349


async def init_db():
    """Создаёт таблицы и запоминает владельца. Повторный запуск безопасен."""

    if engine is None:
        raise RuntimeError(
            "DATABASE_URL не найден. Проверь настройки окружения."
        )

    await create_tables()

    # Добавляем владельца только если он ещё не задан
    async with AsyncSessionLocal() as session:
        async with session.begin():
            if await session.get(ShopSettings, 1) is None:
                session.add(
                    ShopSettings(
                        id=1,
                        owner_telegram_id=int(
                            os.getenv("ADMIN_ID") or INITIAL_OWNER_ID
                        ),
                    )
                )


async def main():
    await init_db()
    print("Инициализация базы данных завершена.")
    await engine.dispose()


if __name__ == "__main__":
    asyncio.run(main())
