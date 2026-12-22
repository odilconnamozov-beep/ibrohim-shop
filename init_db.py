
import asyncio

from dotenv import load_dotenv

load_dotenv()

from database import (
    Base,
    engine,
    AsyncSessionLocal,
    ShopSettings,
)

from sqlalchemy import select


INITIAL_OWNER_ID = 5054139349


async def init_db():

    if engine is None or AsyncSessionLocal is None:
        raise RuntimeError(
            "DATABASE_URL не найден. Проверь настройки окружения."
        )

    # Создаём таблицы, если их ещё нет
    async with engine.begin() as connection:
        await connection.run_sync(Base.metadata.create_all)

    # Добавляем владельца только если он ещё не задан
    async with AsyncSessionLocal() as session:
        async with session.begin():

            result = await session.execute(
                select(ShopSettings).limit(1)
            )

            settings = result.scalar_one_or_none()

            if settings is None:
                session.add(
                    ShopSettings(
                        id=1,
                        owner_telegram_id=INITIAL_OWNER_ID,
                    )
                )
                print("Владелец IBROHIM SHOP добавлен.")

            else:
                print(
                    "Владелец уже существует. "
                    "Изменения не внесены."
                )

    print("Инициализация базы данных завершена.")

    await engine.dispose()


if __name__ == "__main__":
    asyncio.run(init_db())
