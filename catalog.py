
from aiogram import Router, F
from aiogram.types import Message
from aiogram.utils.keyboard import InlineKeyboardBuilder
from sqlalchemy import select

from database import Product, AsyncSessionLocal

router = Router()


@router.message(F.text == "🛍 Каталог товаров")
async def show_catalog(message: Message):

    if AsyncSessionLocal is None:
        await message.answer("⚠️ Каталог временно недоступен.")
        return

    async with AsyncSessionLocal() as session:
        result = await session.execute(
            select(Product)
            .where(Product.is_active.is_(True))
            .order_by(Product.id.desc())
        )
        products = result.scalars().all()

    if not products:
        await message.answer("🛍 Пока товаров нет.")
        return

    await message.answer("🛍 Наш каталог товаров:")

    for product in products:
        caption = (
            f"🛍 {product.name}\n\n"
            f"💰 Цена: {product.price:.2f} TJS\n"
            f"📦 Остаток: {product.stock}"
        )

        if product.description:
            caption += f"\n\n📝 {product.description}"

        if product.stock > 0:
            builder = InlineKeyboardBuilder()
            builder.button(
                text="🛒 Добавить в корзину",
                callback_data=f"add_to_cart:{product.id}"
            )

            if product.photo_id:
                await message.answer_photo(
                    photo=product.photo_id,
                    caption=caption,
                    reply_markup=builder.as_markup()
                )
            else:
                await message.answer(
                    caption,
                    reply_markup=builder.as_markup()
                )
        else:
            await message.answer(
                caption + "\n\n❌ Нет в наличии"
            )
