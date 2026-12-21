from aiogram import Router, F
from aiogram.types import Message
from sqlalchemy import select
from database import Product, engine

router = Router()


@router.message(F.text == "🛍 Каталог товаров")
async def show_catalog(message: Message):
    if engine is None:
        await message.answer("Каталог временно недоступен.")
        return

    from database import Base

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    async with engine.connect() as conn:
        result = await conn.execute(
            select(Product).where(Product.is_active == True)
        )
        products = result.fetchall()

    if not products:
        await message.answer("🛍 Пока товаров нет. Скоро каталог откроется!")
        return

    for product in products:
        await message.answer(
            f"🛍 {product.name}\n"
            f"💰 Цена: {product.price} TJS\n"
            f"📦 Остаток: {product.stock}"
        )
