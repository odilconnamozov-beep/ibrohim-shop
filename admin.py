"""Панель владельца: добавление, изменение и удаление товаров."""

import math
import os

from aiogram import Router, F
from aiogram.filters import Command, StateFilter
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import CallbackQuery, Message
from aiogram.utils.keyboard import InlineKeyboardBuilder
from sqlalchemy import delete, func, select

from database import AsyncSessionLocal, CartItem, Product
from keyboards import ADMIN_PANEL

PAGE_SIZE = 8
MAX_NAME = 200
MAX_DESCRIPTION = 700  # подпись к фото в Telegram ограничена 1024 символами
MAX_PRICE = 1_000_000_000
MAX_STOCK = 1_000_000


def is_admin(user_id):
    admin_id = os.getenv("ADMIN_ID", "").strip()
    return bool(admin_id) and str(user_id) == admin_id


router = Router()
# Всё в этом роутере доступно только владельцу и только в личном чате
router.message.filter(F.chat.type == "private", F.from_user.id.func(is_admin))
router.callback_query.filter(F.from_user.id.func(is_admin))


class AddProduct(StatesGroup):
    photo = State()
    name = State()
    description = State()
    price = State()
    stock = State()
    confirm = State()


class EditProduct(StatesGroup):
    value = State()


PROMPTS = {
    "photo": "📷 Отправьте фото товара.",
    "name": "✏️ Введите название товара.",
    "description": "📝 Введите описание товара.",
    "price": "💰 Введите цену в TJS, например 150 или 99,50.",
    "stock": "📦 Введите количество на складе, например 10.",
}


def keyboard(*buttons):
    builder = InlineKeyboardBuilder()
    for text, data in buttons:
        builder.button(text=text, callback_data=data)
    builder.adjust(1)
    return builder.as_markup()


def step_keyboard(skip=None):
    buttons = [(skip, "adm:skip")] if skip else []
    return keyboard(*buttons, ("❌ Отмена", "adm:cancel"))


def panel_keyboard():
    return keyboard(
        ("➕ Добавить товар", "adm:add"),
        ("📋 Мои товары", "adm:list:0"),
    )


def parse_value(field, message):
    """Возвращает (значение, текст ошибки)."""
    if field == "photo":
        if not message.photo:
            return None, "Нужно именно фото (не файл и не текст)."
        return message.photo[-1].file_id, None

    text = (message.text or "").strip()
    if not text or text.startswith("/"):
        return None, "Отправьте ответ обычным текстом."

    if field == "name":
        if len(text) > MAX_NAME:
            return None, f"Слишком длинно, максимум {MAX_NAME} символов."
        return text, None

    if field == "description":
        if len(text) > MAX_DESCRIPTION:
            return None, f"Слишком длинно, максимум {MAX_DESCRIPTION} символов."
        return text, None

    if field == "price":
        try:
            price = float(text.replace(" ", "").replace(",", "."))
        except ValueError:
            price = 0
        if not math.isfinite(price) or not 0 < price <= MAX_PRICE:
            return None, "Цена должна быть числом больше нуля."
        return round(price, 2), None

    if not (text.isascii() and text.isdigit()) or int(text) > MAX_STOCK:
        return None, f"Количество — целое число от 0 до {MAX_STOCK}."
    return int(text), None


def describe(name, description, price, stock):
    text = f"🛍 {name}\n\n💰 Цена: {price:.2f} TJS\n📦 Остаток: {stock}"
    if description:
        text += f"\n\n📝 {description}"
    return text[:1024]


async def send_card(message, text, photo_id, markup):
    if photo_id:
        await message.answer_photo(photo=photo_id, caption=text, reply_markup=markup)
    else:
        await message.answer(text, reply_markup=markup)


async def database_missing(message):
    if AsyncSessionLocal is None:
        await message.answer("⚠️ База данных не подключена.")
        return True
    return False


# ---------- Панель и список ----------

@router.message(Command("admin"))
@router.message(F.text == ADMIN_PANEL)
async def admin_menu(message: Message, state: FSMContext):
    await state.clear()
    await message.answer("👑 IBROHIM SHOP — панель владельца", reply_markup=panel_keyboard())


@router.message(Command("cancel"))
async def cancel_command(message: Message, state: FSMContext):
    await state.clear()
    await message.answer("Действие отменено.", reply_markup=panel_keyboard())


@router.callback_query(F.data == "adm:cancel")
async def cancel_button(callback: CallbackQuery, state: FSMContext):
    await state.clear()
    await callback.answer()
    await callback.message.answer("Действие отменено.", reply_markup=panel_keyboard())


async def show_list(message, page):
    if await database_missing(message):
        return
    async with AsyncSessionLocal() as session:
        active = Product.is_active.is_(True)
        total = await session.scalar(select(func.count(Product.id)).where(active))
        page = max(0, min(page, (total - 1) // PAGE_SIZE))
        products = (await session.scalars(
            select(Product).where(active).order_by(Product.id.desc())
            .offset(page * PAGE_SIZE).limit(PAGE_SIZE)
        )).all()

    if not products:
        await message.answer("Товаров пока нет.", reply_markup=panel_keyboard())
        return

    builder = InlineKeyboardBuilder()
    for product in products:
        builder.button(
            text=f"#{product.id} {product.name[:30]} — {product.price:.2f} TJS",
            callback_data=f"adm:view:{product.id}",
        )
    if page > 0:
        builder.button(text="⬅️ Назад", callback_data=f"adm:list:{page - 1}")
    if (page + 1) * PAGE_SIZE < total:
        builder.button(text="Вперёд ➡️", callback_data=f"adm:list:{page + 1}")
    builder.button(text="➕ Добавить товар", callback_data="adm:add")
    builder.adjust(1)
    await message.answer(f"📋 Ваши товары: {total}", reply_markup=builder.as_markup())


@router.message(Command("products"))
async def products_command(message: Message, state: FSMContext):
    await state.clear()
    await show_list(message, 0)


@router.callback_query(F.data.startswith("adm:list:"))
async def products_page(callback: CallbackQuery, state: FSMContext):
    await state.clear()
    await callback.answer()
    await show_list(callback.message, int(callback.data.split(":")[2]))


async def show_product(message, product_id):
    if await database_missing(message):
        return
    async with AsyncSessionLocal() as session:
        product = await session.get(Product, product_id)
    if product is None or not product.is_active:
        await message.answer("Товар не найден.", reply_markup=panel_keyboard())
        return
    prefix = f"adm:edit:{product.id}"
    markup = keyboard(
        ("📷 Изменить фото", f"{prefix}:photo"),
        ("✏️ Изменить название", f"{prefix}:name"),
        ("📝 Изменить описание", f"{prefix}:description"),
        ("💰 Изменить цену", f"{prefix}:price"),
        ("📦 Изменить количество", f"{prefix}:stock"),
        ("🗑 Удалить товар", f"adm:delete:{product.id}"),
        ("⬅️ К списку", "adm:list:0"),
    )
    text = describe(product.name, product.description, product.price, product.stock)
    await send_card(message, text, product.photo_id, markup)


@router.callback_query(F.data.startswith("adm:view:"))
async def view_product(callback: CallbackQuery, state: FSMContext):
    await state.clear()
    await callback.answer()
    await show_product(callback.message, int(callback.data.split(":")[2]))


# ---------- Добавление ----------

@router.message(Command("addproduct"))
async def add_command(message: Message, state: FSMContext):
    await start_adding(message, state)


@router.callback_query(F.data == "adm:add")
async def add_button(callback: CallbackQuery, state: FSMContext):
    await callback.answer()
    await start_adding(callback.message, state)


async def start_adding(message, state):
    if await database_missing(message):
        return
    await state.clear()
    await state.set_state(AddProduct.photo)
    await message.answer(PROMPTS["photo"], reply_markup=step_keyboard("⏭ Без фото"))


async def next_step(message, state, field, value):
    await state.update_data({field: value})
    if field == "photo":
        await state.set_state(AddProduct.name)
        await message.answer(PROMPTS["name"], reply_markup=step_keyboard())
    elif field == "name":
        await state.set_state(AddProduct.description)
        await message.answer(PROMPTS["description"], reply_markup=step_keyboard("⏭ Без описания"))
    elif field == "description":
        await state.set_state(AddProduct.price)
        await message.answer(PROMPTS["price"], reply_markup=step_keyboard())
    elif field == "price":
        await state.set_state(AddProduct.stock)
        await message.answer(PROMPTS["stock"], reply_markup=step_keyboard())
    else:
        await state.set_state(AddProduct.confirm)
        data = await state.get_data()
        text = describe(data["name"], data["description"], data["price"], data["stock"])
        markup = keyboard(("✅ Сохранить", "adm:save"), ("❌ Отмена", "adm:cancel"))
        await message.answer("Проверьте товар и нажмите «Сохранить»:")
        await send_card(message, text, data["photo"], markup)


@router.message(StateFilter(
    AddProduct.photo, AddProduct.name, AddProduct.description,
    AddProduct.price, AddProduct.stock,
))
async def add_input(message: Message, state: FSMContext):
    field = (await state.get_state()).split(":")[1]
    value, error = parse_value(field, message)
    if error:
        await message.answer(f"⚠️ {error}\n\n{PROMPTS[field]}")
        return
    await next_step(message, state, field, value)


@router.callback_query(F.data == "adm:skip", StateFilter(AddProduct.photo, AddProduct.description))
async def add_skip(callback: CallbackQuery, state: FSMContext):
    await callback.answer()
    field = (await state.get_state()).split(":")[1]
    await next_step(callback.message, state, field, None)


@router.callback_query(F.data == "adm:save", AddProduct.confirm)
async def add_save(callback: CallbackQuery, state: FSMContext):
    data = await state.get_data()
    async with AsyncSessionLocal() as session:
        product = Product(
            name=data["name"],
            description=data["description"],
            price=data["price"],
            stock=data["stock"],
            photo_id=data["photo"],
            is_active=True,
        )
        session.add(product)
        await session.commit()
    # Черновик очищается только после записи: при сбое можно нажать ещё раз
    await state.clear()
    await callback.answer("Сохранено")
    await callback.message.answer(f"✅ Товар #{product.id} сохранён.", reply_markup=panel_keyboard())


# ---------- Изменение ----------

@router.callback_query(F.data.startswith("adm:edit:"))
async def edit_start(callback: CallbackQuery, state: FSMContext):
    _, _, product_id, field = callback.data.split(":")
    await state.clear()
    await state.set_state(EditProduct.value)
    await state.update_data(product_id=int(product_id), field=field)
    await callback.answer()
    skip = {"photo": "🗑 Убрать фото", "description": "🗑 Убрать описание"}.get(field)
    await callback.message.answer(PROMPTS[field], reply_markup=step_keyboard(skip))


async def save_edit(message, state, value):
    data = await state.get_data()
    async with AsyncSessionLocal() as session:
        product = await session.get(Product, data["product_id"])
        if product is None or not product.is_active:
            await state.clear()
            await message.answer("Товар не найден.", reply_markup=panel_keyboard())
            return
        column = "photo_id" if data["field"] == "photo" else data["field"]
        setattr(product, column, value)
        await session.commit()
    await state.clear()
    await message.answer("✅ Изменения сохранены.")
    await show_product(message, data["product_id"])


@router.message(EditProduct.value)
async def edit_input(message: Message, state: FSMContext):
    field = (await state.get_data())["field"]
    value, error = parse_value(field, message)
    if error:
        await message.answer(f"⚠️ {error}\n\n{PROMPTS[field]}")
        return
    await save_edit(message, state, value)


@router.callback_query(F.data == "adm:skip", EditProduct.value)
async def edit_clear(callback: CallbackQuery, state: FSMContext):
    await callback.answer()
    if (await state.get_data())["field"] in ("photo", "description"):
        await save_edit(callback.message, state, None)


# ---------- Удаление ----------

@router.callback_query(F.data.startswith("adm:delete:"))
async def delete_ask(callback: CallbackQuery, state: FSMContext):
    await state.clear()
    product_id = int(callback.data.split(":")[2])
    await callback.answer()
    await callback.message.answer(
        f"Удалить товар #{product_id} из магазина?",
        reply_markup=keyboard(
            ("🗑 Да, удалить", f"adm:confirm_delete:{product_id}"),
            ("⬅️ Нет, вернуться", f"adm:view:{product_id}"),
        ),
    )


@router.callback_query(F.data.startswith("adm:confirm_delete:"))
async def delete_confirm(callback: CallbackQuery):
    if await database_missing(callback.message):
        await callback.answer()
        return
    product_id = int(callback.data.split(":")[2])
    async with AsyncSessionLocal() as session:
        product = await session.get(Product, product_id)
        if product is not None:
            # Товар скрывается, запись в базе сохраняется
            product.is_active = False
            await session.execute(delete(CartItem).where(CartItem.product_id == product_id))
            await session.commit()
    await callback.answer("Удалено")
    await callback.message.answer(f"🗑 Товар #{product_id} удалён.", reply_markup=panel_keyboard())


# Кнопки из устаревших сообщений (например, после перезапуска бота)
@router.callback_query(F.data.startswith("adm:"))
async def stale_button(callback: CallbackQuery):
    await callback.answer("Кнопка устарела. Откройте /admin.", show_alert=True)
