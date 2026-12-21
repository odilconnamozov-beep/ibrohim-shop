from sqlalchemy import Column, Integer, String, Boolean
from database import Base


class Seller(Base):
    __tablename__ = "sellers"

    id = Column(Integer, primary_key=True)
    telegram_id = Column(String(50), unique=True, nullable=False)
    name = Column(String(200), nullable=False)
    phone = Column(String(30))
    shop_name = Column(String(200))
    is_active = Column(Boolean, default=True)
