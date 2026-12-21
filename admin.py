import os

from aiogram import Router, F
from aiogram.filters import Command
from aiogram.types import Message
from sqlalchemy import select

from database import Product, SessionLocal

router = Router()

ADMIN_ID = os.getenv("ADMIN_ID")


def is_admin(message: Message):
    return ADMIN_ID and str(message.from_user.id) == ADMIN_ID


@router.message(Command("admin"))
async def admin_menu(message: Message):
    if not is_admin(message):
        return

    await message.answer(
        "👑 IBROHIM ADMIN\n\n"
        "Добавление товара: /addproduct\n"
        "Список товаров: /products"
    )


@router.message(Command("products"))
async def products_list(message: Message):
    if not is_admin(message):
        return

    async with SessionLocal() as session:
        result = await session.execute(select(Product))
        products = result.scalars().all()

    if not products:
        await message.answer("Товаров пока нет.")
        return

    for product in products:
        await message.answer(
            f"#{product.id} {product.name}\n"
            f"Цена: {product.price} TJS\n"
            f"Остаток: {product.stock}"
        )
