import os

from sqlalchemy import (
    BigInteger,
    Boolean,
    Column,
    Float,
    Integer,
    String,
    Text,
)
from sqlalchemy.ext.asyncio import (
    create_async_engine,
    async_sessionmaker,
)
from sqlalchemy.orm import DeclarativeBase


def _async_url(url):
    # Railway выдаёт postgresql://, а SQLAlchemy нужен драйвер asyncpg
    for prefix in ("postgresql://", "postgres://"):
        if url.startswith(prefix):
            return "postgresql+asyncpg://" + url[len(prefix):]
    return url


DATABASE_URL = os.getenv("DATABASE_URL")

engine = (
    create_async_engine(
        _async_url(DATABASE_URL),
        pool_pre_ping=True,
    )
    if DATABASE_URL
    else None
)

AsyncSessionLocal = (
    async_sessionmaker(
        engine,
        expire_on_commit=False,
    )
    if engine
    else None
)


class Base(DeclarativeBase):
    pass


class Product(Base):
    __tablename__ = "products"

    id = Column(Integer, primary_key=True)
    name = Column(String(200), nullable=False)
    description = Column(Text)
    category = Column(String(100))
    price = Column(Float, nullable=False)
    photo_id = Column(String(300))
    stock = Column(Integer, default=0)
    is_active = Column(Boolean, default=True)


class CartItem(Base):
    __tablename__ = "cart_items"

    user_id = Column(BigInteger, primary_key=True)
    product_id = Column(Integer, primary_key=True)
    quantity = Column(Integer, nullable=False, default=1)


class ShopSettings(Base):
    __tablename__ = "shop_settings"

    id = Column(Integer, primary_key=True)
    owner_telegram_id = Column(BigInteger, nullable=False)


async def create_tables():
    # Создаёт только отсутствующие таблицы, данные не трогает
    async with engine.begin() as connection:
        await connection.run_sync(Base.metadata.create_all)
