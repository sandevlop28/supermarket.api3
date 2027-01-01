from datetime import datetime
from decimal import Decimal

from sqlalchemy import (
    BigInteger,
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Integer,
    Numeric,
    String,
)

from sqlalchemy.orm import Mapped, mapped_column

from app.db import Base
from app.models.identity import utc_now


# Category Table
class Category(Base):
    __tablename__ = "categories"
    __table_args__ = {"mysql_engine": "InnoDB"}

    id: Mapped[int] = mapped_column(
        BigInteger, primary_key=True, autoincrement=True
    )

    name: Mapped[str] = mapped_column(
        String(100), unique=True, nullable=False
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime, default=utc_now, nullable=False
    )


# Product Table
class Product(Base):
    __tablename__ = "products"

    __table_args__ = (
        CheckConstraint("price > 0", name="ck_product_price"),
        CheckConstraint("stock >= 0", name="ck_product_stock"),
        CheckConstraint("min_stock >= 0", name="ck_product_min_stock"),
        {"mysql_engine": "InnoDB"}
    )

    id: Mapped[int] = mapped_column(
        BigInteger, primary_key=True, autoincrement=True
    )

    category_id: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("categories.id", ondelete="RESTRICT"),
        nullable=False
    )

    name: Mapped[str] = mapped_column(
        String(150), nullable=False, index=True
    )

    barcode: Mapped[str] = mapped_column(
        String(50), unique=True, nullable=False
    )

    price: Mapped[Decimal] = mapped_column(
        Numeric(14, 2), nullable=False
    )

    stock: Mapped[int] = mapped_column(
        Integer, default=0, nullable=False
    )

    min_stock: Mapped[int] = mapped_column(
        Integer, default=5, nullable=False
    )

    active: Mapped[bool] = mapped_column(
        Boolean, default=True, nullable=False
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime, default=utc_now, nullable=False
    )