from aiogram.types import ReplyKeyboardMarkup, KeyboardButton

CATALOG = "🛍 Каталог товаров"
CART = "🛒 Моя корзина"
ORDERS = "📦 Мои заказы"
PROFILE = "👤 Мой профиль"
SUPPORT = "☎️ Поддержка"
ADMIN_PANEL = "👑 Панель владельца"

MENU_TEXTS = {CATALOG, CART, "🛒 Корзина", ORDERS, PROFILE, SUPPORT, ADMIN_PANEL}


def main_menu(is_owner=False):
    rows = [CATALOG, CART, ORDERS, PROFILE, SUPPORT]
    if is_owner:
        rows.append(ADMIN_PANEL)
    return ReplyKeyboardMarkup(
        keyboard=[[KeyboardButton(text=text)] for text in rows],
        resize_keyboard=True
    )
