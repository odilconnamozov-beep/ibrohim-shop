from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from aiogram.utils.keyboard import InlineKeyboardBuilder
from sqlalchemy import delete, select

from database import Product, CartItem, AsyncSessionLocal

router = Router()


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
        item = await session.get(CartItem, (callback.from_user.id, product_id))
        quantity = item.quantity if item else 0
        if quantity >= product.stock:
            await callback.answer("Нет достаточного количества.")
            return
        if item:
            item.quantity += 1
        else:
            session.add(CartItem(
                user_id=callback.from_user.id,
                product_id=product_id,
                quantity=1,
            ))
        await session.commit()
    await callback.answer("✅ Добавлено в корзину!")


@router.message(F.text.in_(["🛒 Моя корзина", "🛒 Корзина"]))
async def show_cart(message: Message):
    if AsyncSessionLocal is None:
        await message.answer("⚠️ Магазин временно недоступен.")
        return
    async with AsyncSessionLocal() as session:
        result = await session.execute(
            select(Product, CartItem.quantity)
            .join(CartItem, CartItem.product_id == Product.id)
            .where(
                CartItem.user_id == message.from_user.id,
                Product.is_active.is_(True),
                Product.stock > 0,
            )
            .order_by(Product.id)
        )
        rows = result.all()
    if not rows:
        await message.answer("🛒 Ваша корзина пока пуста.")
        return
    total = 0
    text = "🛒 Ваша корзина:\n\n"
    for product, quantity in rows:
        # Остаток мог уменьшиться после добавления в корзину
        quantity = min(quantity, product.stock)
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
        text[-4096:],
        reply_markup=builder.as_markup()
    )


@router.callback_query(F.data == "clear_cart")
async def clear_cart(callback: CallbackQuery):
    if AsyncSessionLocal is None:
        await callback.answer("Магазин временно недоступен.")
        return
    async with AsyncSessionLocal() as session:
        await session.execute(
            delete(CartItem).where(CartItem.user_id == callback.from_user.id)
        )
        await session.commit()
    await callback.message.edit_text("🛒 Корзина очищена.")
    await callback.answer()
