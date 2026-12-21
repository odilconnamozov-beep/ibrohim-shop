from aiogram.types import ReplyKeyboardMarkup, KeyboardButton

def main_menu():
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="🛍 Каталог товаров")],
            [KeyboardButton(text="🛒 Моя корзина")],
            [KeyboardButton(text="📦 Мои заказы")],
            [KeyboardButton(text="👤 Мой профиль")],
            [KeyboardButton(text="☎️ Поддержка")]
        ],
        resize_keyboard=True
    )
