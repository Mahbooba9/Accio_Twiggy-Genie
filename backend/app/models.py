from datetime import datetime, timezone
import uuid

from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    JSON,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import relationship

from app.database import Base


def utc_now() -> datetime:
    """Return current UTC timestamp as naive datetime for SQLite compatibility."""
    return datetime.now(timezone.utc).replace(tzinfo=None)


def new_id(prefix: str = "") -> str:
    uid = uuid.uuid4().hex
    return f"{prefix}{uid[:12]}" if prefix else uid


class User(Base):
    __tablename__ = "users"

    id = Column(String(64), primary_key=True, default=lambda: new_id("usr_"))
    email = Column(String(255), unique=True, index=True, nullable=False)
    name = Column(String(120), nullable=False)
    password_hash = Column(String(255), nullable=False)
    diet = Column(String(20), nullable=False, default="veg")  # veg | jain | eggetarian | nonveg
    allergens = Column(JSON, nullable=False, default=list)
    default_budget = Column(Integer, nullable=False, default=500)
    default_city = Column(String(80), nullable=False, default="Bengaluru")
    is_eval_user = Column(Boolean, nullable=False, default=False)
    created_at = Column(DateTime, nullable=False, default=utc_now)

    addresses = relationship("Address", back_populates="user", cascade="all, delete-orphan")
    cart_items = relationship("CartItem", back_populates="user", cascade="all, delete-orphan")
    orders = relationship("Order", back_populates="user", cascade="all, delete-orphan")
    chat_messages = relationship("ChatMessage", back_populates="user", cascade="all, delete-orphan")


class Address(Base):
    __tablename__ = "addresses"

    id = Column(String(64), primary_key=True, default=lambda: new_id("addr_"))
    user_id = Column(String(64), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    label = Column(String(60), nullable=False, default="Home")
    line1 = Column(String(255), nullable=False)
    city = Column(String(80), nullable=False)
    lat = Column(Float, nullable=False)
    lng = Column(Float, nullable=False)
    is_default = Column(Boolean, nullable=False, default=False)
    created_at = Column(DateTime, nullable=False, default=utc_now)

    user = relationship("User", back_populates="addresses")


class Restaurant(Base):
    __tablename__ = "restaurants"

    id = Column(String(16), primary_key=True)  # R001..R120
    name = Column(String(160), nullable=False, index=True)
    city = Column(String(80), nullable=False, index=True)
    cuisine = Column(String(80), nullable=False, index=True)
    description = Column(Text, nullable=False, default="")
    lat = Column(Float, nullable=False)
    lng = Column(Float, nullable=False)
    rating = Column(Float, nullable=False, index=True)
    open_hours = Column(String(40), nullable=False)
    is_open = Column(Boolean, nullable=False, default=True, index=True)
    price_band = Column(Integer, nullable=False, default=2)

    dishes = relationship("Dish", back_populates="restaurant", cascade="all, delete-orphan")


class Dish(Base):
    __tablename__ = "dishes"

    id = Column(String(16), primary_key=True)  # D0001..D3000
    restaurant_id = Column(String(16), ForeignKey("restaurants.id", ondelete="CASCADE"), nullable=False, index=True)
    name = Column(String(160), nullable=False, index=True)
    veg_type = Column(String(16), nullable=False, index=True)  # veg | egg | nonveg
    jain_friendly = Column(Boolean, nullable=False, default=False, index=True)
    spice_level = Column(Integer, nullable=False, default=1)  # 0..5
    allergens = Column(JSON, nullable=False, default=list)
    price = Column(Integer, nullable=False, index=True)
    prep_minutes = Column(Integer, nullable=False, default=15)
    rating = Column(Float, nullable=False, default=4.0)
    is_available = Column(Boolean, nullable=False, default=True)

    restaurant = relationship("Restaurant", back_populates="dishes")


class CartItem(Base):
    __tablename__ = "cart_items"
    __table_args__ = (UniqueConstraint("user_id", "dish_id", name="uq_cart_user_dish"),)

    id = Column(String(64), primary_key=True, default=lambda: new_id("ci_"))
    user_id = Column(String(64), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    restaurant_id = Column(String(16), ForeignKey("restaurants.id", ondelete="CASCADE"), nullable=False)
    dish_id = Column(String(16), ForeignKey("dishes.id", ondelete="CASCADE"), nullable=False)
    quantity = Column(Integer, nullable=False, default=1)
    updated_at = Column(DateTime, nullable=False, default=utc_now, onupdate=utc_now)

    user = relationship("User", back_populates="cart_items")
    restaurant = relationship("Restaurant")
    dish = relationship("Dish")


class OrderConfirmation(Base):
    __tablename__ = "order_confirmations"

    id = Column(String(96), primary_key=True)  # cryptographically random token
    user_id = Column(String(64), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    restaurant_id = Column(String(16), ForeignKey("restaurants.id", ondelete="CASCADE"), nullable=False)
    address_id = Column(String(64), nullable=True)
    delivery_address_text = Column(String(300), nullable=False)
    subtotal = Column(Integer, nullable=False)
    delivery_fee = Column(Integer, nullable=False)
    taxes = Column(Integer, nullable=False)
    total = Column(Integer, nullable=False)
    eta_minutes = Column(Integer, nullable=False)
    items_snapshot = Column(JSON, nullable=False)
    requires_high_value_reconfirm = Column(Boolean, nullable=False, default=False)
    expires_at = Column(DateTime, nullable=False)
    used_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, nullable=False, default=utc_now)


class Order(Base):
    __tablename__ = "orders"

    id = Column(String(64), primary_key=True, default=lambda: new_id("ORD-"))
    user_id = Column(String(64), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    restaurant_id = Column(String(16), ForeignKey("restaurants.id", ondelete="CASCADE"), nullable=False)
    restaurant_name = Column(String(160), nullable=False)
    delivery_address_text = Column(String(300), nullable=False)
    status = Column(String(32), nullable=False, default="PLACED", index=True)
    subtotal = Column(Integer, nullable=False)
    delivery_fee = Column(Integer, nullable=False)
    taxes = Column(Integer, nullable=False)
    total = Column(Integer, nullable=False)
    eta_minutes = Column(Integer, nullable=False)
    confirmation_id = Column(String(96), nullable=False, unique=True)
    created_at = Column(DateTime, nullable=False, default=utc_now)
    updated_at = Column(DateTime, nullable=False, default=utc_now, onupdate=utc_now)

    user = relationship("User", back_populates="orders")
    items = relationship("OrderItem", back_populates="order", cascade="all, delete-orphan")


class OrderItem(Base):
    __tablename__ = "order_items"

    id = Column(String(64), primary_key=True, default=lambda: new_id("oi_"))
    order_id = Column(String(64), ForeignKey("orders.id", ondelete="CASCADE"), nullable=False, index=True)
    dish_id = Column(String(16), ForeignKey("dishes.id", ondelete="RESTRICT"), nullable=False)
    dish_name = Column(String(160), nullable=False)
    unit_price = Column(Integer, nullable=False)
    quantity = Column(Integer, nullable=False)
    line_total = Column(Integer, nullable=False)

    order = relationship("Order", back_populates="items")


class ChatMessage(Base):
    __tablename__ = "chat_messages"

    id = Column(String(64), primary_key=True, default=lambda: new_id("msg_"))
    user_id = Column(String(64), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    role = Column(String(16), nullable=False)  # user | assistant
    content = Column(Text, nullable=False)
    tool_calls = Column(JSON, nullable=False, default=list)
    created_at = Column(DateTime, nullable=False, default=utc_now)

    user = relationship("User", back_populates="chat_messages")

