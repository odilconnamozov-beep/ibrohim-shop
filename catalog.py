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

    async with engine.connect() as conn:
        result = await conn.execute(
            select(Product).where(Product.is_active.is_(True))
        )
        products = result.scalars().all()

    if not products:
        await message.answer("🛍 Пока товаров нет.")
        return

    for product in products:
        await message.answer(
            f"🛍 {product.name}\n"
            f"💰 Цена: {product.price} TJS\n"
            f"📦 Остаток: {product.stock}"
        )
