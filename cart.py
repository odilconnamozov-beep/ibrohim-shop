from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from aiogram.utils.keyboard import InlineKeyboardBuilder
from sqlalchemy import select
from database import Product, AsyncSessionLocal
router = Router()
carts = {}
@router.callback_query(F.data.startswith("add_to_cart:"))
async def add_to_cart(callback: CallbackQuery):
    product_id = int(callback.data.split(":")[1])
    if AsyncSessionLocal is None:
        await callback.answer("Магазин временно недоступен.")
        return
    async with AsyncSessionLocal() as session:
        product = await session.get(Product, product_id)
        if product is None or not product.is_active:
            await callback.answer("Товар больше недоступен.")
            return
        user_id = callback.from_user.id
        cart = carts.setdefault(user_id, {})
        quantity = cart.get(product_id, 0)
        if quantity >= product.stock:
            await callback.answer("Нет достаточного количества.")
            return
        cart[product_id] = quantity + 1
    await callback.answer("✅ Добавлено в корзину!")
@router.message(F.text.in_(["🛒 Моя корзина", "🛒 Корзина"]))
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
    if not products:
        carts.pop(user_id, None)
        await message.answer("Товары больше недоступны.")
        return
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
    await message.answer(
        text,
        reply_markup=builder.as_markup()
    )
@router.callback_query(F.data == "clear_cart")
async def clear_cart(callback: CallbackQuery):
    carts.pop(callback.from_user.id, None)
    await callback.message.edit_text("🛒 Корзина очищена.")
    await callback.answer()
