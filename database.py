
import os

from sqlalchemy import (
    Column,
    Integer,
    String,
    Float,
    Boolean,
    Text,
)
from sqlalchemy.ext.asyncio import (
    create_async_engine,
    async_sessionmaker,
)
from sqlalchemy.orm import DeclarativeBase

DATABASE_URL = os.getenv("DATABASE_URL")

engine = (
    create_async_engine(
        DATABASE_URL,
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
