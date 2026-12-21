from sqlalchemy import Column, Integer, String, Float, ForeignKey
from database import Base


class Order(Base):
    __tablename__ = "orders"

    id = Column(Integer, primary_key=True)
    buyer_telegram_id = Column(String(50), nullable=False)
    buyer_name = Column(String(200))
    phone = Column(String(30))
    address = Column(String(500))
    total_price = Column(Float, nullable=False, default=0)
    status = Column(String(50), default="new")


class OrderItem(Base):
    __tablename__ = "order_items"

    id = Column(Integer, primary_key=True)
    order_id = Column(Integer, ForeignKey("orders.id"))
    product_id = Column(Integer, ForeignKey("products.id"))
    seller_id = Column(Integer, ForeignKey("sellers.id"))
    quantity = Column(Integer, default=1)
    price = Column(Float, nullable=False)
