from datetime import datetime
from decimal import Decimal

from sqlalchemy import (
    BigInteger,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Integer,
    Numeric,
    String,
    UniqueConstraint,
)

from sqlalchemy.orm import Mapped, mapped_column

from app.db import Base
from app.models.identity import utc_now


# Sales Table
class Sale(Base):
    __tablename__ = "sales"

    __table_args__ = (
        CheckConstraint(
            "total > 0",
            name="ck_sale_total"
        ),
        CheckConstraint(
            "payment_method IN ('CASH', 'UPI')",
            name="ck_sale_payment_method"
        ),
        {"mysql_engine": "InnoDB"}
    )

    id: Mapped[int] = mapped_column(
        BigInteger, primary_key=True, autoincrement=True
    )

    user_id: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("users.id", ondelete="RESTRICT"),
        nullable=False
    )

    bill_no: Mapped[str] = mapped_column(
        String(50), unique=True, nullable=False
    )

    request_key: Mapped[str] = mapped_column(
        String(64), unique=True, nullable=False
    )

    request_hash: Mapped[str] = mapped_column(
        String(64), nullable=False
    )

    payment_method: Mapped[str] = mapped_column(
        String(10), nullable=False
    )

    total: Mapped[Decimal] = mapped_column(
        Numeric(14, 2), nullable=False
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=utc_now,
        nullable=False,
        index=True
    )


# Sale Items Table
class SaleItem(Base):
    __tablename__ = "sale_items"

    __table_args__ = (
        CheckConstraint(
            "qty > 0",
            name="ck_sale_item_qty"
        ),
        CheckConstraint(
            "unit_price > 0",
            name="ck_sale_item_price"
        ),
        CheckConstraint(
            "line_total = qty * unit_price",
            name="ck_sale_item_total"
        ),
        UniqueConstraint(
            "sale_id",
            "product_id",
            name="uq_sale_product"
        ),
        {"mysql_engine": "InnoDB"}
    )

    id: Mapped[int] = mapped_column(
        BigInteger, primary_key=True, autoincrement=True
    )

    sale_id: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("sales.id", ondelete="RESTRICT"),
        nullable=False
    )

    product_id: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("products.id", ondelete="RESTRICT"),
        nullable=False
    )

    product_name: Mapped[str] = mapped_column(
        String(150), nullable=False
    )

    qty: Mapped[int] = mapped_column(
        Integer, nullable=False
    )

    unit_price: Mapped[Decimal] = mapped_column(
        Numeric(14, 2), nullable=False
    )

    line_total: Mapped[Decimal] = mapped_column(
        Numeric(14, 2), nullable=False
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime, default=utc_now, nullable=False
    )