
from aiogram import Router, F
from aiogram.types import Message
from aiogram.utils.keyboard import InlineKeyboardBuilder
from sqlalchemy import select

from database import Product, AsyncSessionLocal

router = Router()

# Временная корзина покупателей
carts = {}


@router.message(F.text == "🛒 Корзина")
async def show_cart(message: Message):
    user_id = message.from_user.id
    cart = carts.get(user_id, {})

    if not cart:
        await message.answer("🛒 Ваша корзина пока пуста.")
        return

    if AsyncSessionLocal is None:
        await message.answer("⚠️ Магазин временно недоступен.")
        return

    async with AsyncSessionLocal() as session:
        result = await session.execute(
            select(Product).where(
                Product.id.in_(list(cart.keys())),
                Product.is_active.is_(True)
            )
        )
        products = result.scalars().all()

    total = 0
    text = "🛒 Ваша корзина:\n\n"

    for product in products:
        quantity = cart.get(product.id, 0)
        subtotal = product.price * quantity
        total += subtotal

        text += (
            f"📦 {product.name}\n"
            f"Количество: {quantity}\n"
            f"Сумма: {subtotal:.2f} TJS\n\n"
        )

    text += f"💰 Итого: {total:.2f} TJS"

    builder = InlineKeyboardBuilder()
    builder.button(
        text="🗑 Очистить корзину",
        callback_data="clear_cart"
    )
    builder.adjust(1)

    await message.answer(
        text,
        reply_markup=builder.as_markup()
    )


@router.callback_query(F.data == "clear_cart")
async def clear_cart(callback):
    carts.pop(callback.from_user.id, None)
    await callback.message.edit_text("🛒 Корзина очищена.")
    await callback.answer()
