from datetime import date, datetime, timedelta, timezone
from decimal import Decimal
from hashlib import sha256
import json
from typing import Annotated, Literal
from uuid import UUID, uuid4
from zoneinfo import ZoneInfo

from fastapi import APIRouter, Depends, HTTPException, Query, Response
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.db import get_db
from app.dependencies import require_admin
from app.models import ActivityLog, Product, Sale, SaleItem, Setting, User

router = APIRouter(tags=["Sales"], dependencies=[Depends(require_admin)])
Db = Annotated[Session, Depends(get_db)]


class Line(BaseModel):
    model_config = ConfigDict(extra="forbid")
    product_id: int = Field(strict=True, gt=0, le=2**63-1)
    qty: int = Field(strict=True, gt=0, le=2147483647)
    unit_price: Decimal = Field(gt=0, max_digits=14, decimal_places=2)


class Checkout(BaseModel):
    model_config = ConfigDict(extra="forbid")
    request_key: UUID
    payment_method: Literal["CASH", "UPI"]
    items: list[Line] = Field(min_length=1, max_length=200)


def store(db):
    config = db.get(Setting, 1)
    if not config:
        raise HTTPException(503, "Store setup incomplete")
    return config


def summary(sale):
    return dict(id=sale.id, bill_no=sale.bill_no, total=str(sale.total),
                payment_method=sale.payment_method,
                created_at=sale.created_at.replace(tzinfo=timezone.utc))


def receipt(db, sale):
    if not sale:
        raise HTTPException(404, "Receipt not found")
    shop = store(db)
    items = db.scalars(select(SaleItem).where(SaleItem.sale_id == sale.id)
                       .order_by(SaleItem.id))
    return dict(**summary(sale), store_name=shop.store_name, address=shop.address,
                items=[dict(product_id=i.product_id, name=i.product_name, qty=i.qty,
                            unit_price=str(i.unit_price), line_total=str(i.line_total))
                       for i in items])


@router.get("/sales/by-key/{key}")
def recover(key: UUID, db: Db, user: User = Depends(require_admin)):
    sale = db.scalar(select(Sale).where(Sale.request_key == str(key), Sale.user_id == user.id))
    return receipt(db, sale)


@router.get("/sales/{sale_id}")
def detail(sale_id: int, db: Db):
    return receipt(db, db.get(Sale, sale_id))


@router.post("/sales", status_code=201)
def checkout(data: Checkout, db: Db, response: Response, user: User = Depends(require_admin)):
    quantities, expected = {}, {}
    for line in data.items:
        pid = line.product_id
        if expected.setdefault(pid, line.unit_price) != line.unit_price:
            raise HTTPException(422, "Conflicting prices for one item")
        quantities[pid] = quantities.get(pid, 0) + line.qty
    ids = sorted(quantities)
    key = str(data.request_key)
    canonical = [data.payment_method, [(p, quantities[p], format(expected[p], ".2f")) for p in ids]]
    fingerprint = sha256(json.dumps(canonical).encode()).hexdigest()
    lookup = select(Sale).where(Sale.request_key == key)

    def replay(previous):
        if previous.user_id != user.id or previous.request_hash != fingerprint:
            raise HTTPException(409, "Checkout key belongs to a different sale")
        response.status_code = 200
        return receipt(db, previous)

    previous = db.scalar(lookup)
    if previous:
        return replay(previous)

    # Reserve the key before touching inventory. Concurrent retries wait on its unique index.
    total = sum(quantities[p] * expected[p] for p in ids)
    if total >= 10**12:
        raise HTTPException(422, "Sale total exceeds the allowed maximum")
    sale = Sale(created_at=datetime.now(timezone.utc).replace(tzinfo=None, microsecond=0),
                user_id=user.id, bill_no=f"{store(db).receipt_prefix}-{uuid4().hex[:12].upper()}",
                request_key=key, request_hash=fingerprint, total=total,
                payment_method=data.payment_method)
    db.add(sale)
    try:
        db.flush()
        products = db.scalars(select(Product).where(Product.id.in_(ids))
                              .order_by(Product.id).with_for_update()).all()
        if len(products) != len(ids):
            raise HTTPException(409, "A product is no longer available")
        actual = Decimal("0.00")
        for product in products:
            qty = quantities[product.id]
            if not product.active or product.stock < qty:
                raise HTTPException(409, f"{product.name}: insufficient stock or inactive")
            if product.price != expected[product.id]:
                raise HTTPException(409, f"{product.name}: price changed. Remove and add again.")
            amount = qty * product.price
            actual += amount
            product.stock -= qty
            db.add(SaleItem(sale_id=sale.id, product_id=product.id, product_name=product.name,
                            unit_price=product.price, qty=qty, line_total=amount))
        sale.total = actual
        db.add(ActivityLog(actor_id=user.id, action="CREATE_SALE", entity_type="sale",
                           entity_id=sale.id, safe_details={"bill": sale.bill_no, "total": str(actual)}))
        db.commit()
    except IntegrityError:
        db.rollback()
        previous = db.scalar(lookup)
        if previous:
            return replay(previous)
        raise
    except Exception:
        db.rollback()
        raise
    return receipt(db, sale)


def bounds(day, zone):
    start = datetime.combine(day, datetime.min.time(), tzinfo=zone)
    return [t.astimezone(timezone.utc).replace(tzinfo=None)
            for t in (start, start + timedelta(days=1))]


@router.get("/sales")
def history(db: Db, day: date | None = Query(None, alias="date"),
            page: int = Query(1, ge=1), limit: int = Query(25, ge=1, le=100)):
    where = []
    if day:
        if not 2000 <= day.year <= 9998:
            raise HTTPException(422, "Choose a date from year 2000 onwards")
        start, end = bounds(day, ZoneInfo(store(db).timezone))
        where = [Sale.created_at >= start, Sale.created_at < end]
    count, total = db.execute(select(func.count(Sale.id), func.sum(Sale.total)).where(*where)).one()
    rows = db.scalars(select(Sale).where(*where).order_by(Sale.created_at.desc(), Sale.id.desc())
                      .offset((page-1)*limit).limit(limit))
    return dict(count=count, total=str(total or 0), items=[summary(s) for s in rows])


@router.get("/dashboard", tags=["Dashboard"])
def dashboard(db: Db):
    shop = store(db)
    zone = ZoneInfo(shop.timezone)
    today = datetime.now(zone).date()
    days = []
    for offset in range(6, -1, -1):
        day = today - timedelta(days=offset)
        start, end = bounds(day, zone)
        count, total = db.execute(select(func.count(Sale.id), func.sum(Sale.total)).where(
            Sale.created_at >= start, Sale.created_at < end)).one()
        days.append(dict(day=day, bills=count, total=str(total or 0)))
    active = select(func.count(Product.id)).where(Product.active.is_(True))
    recent = db.scalars(select(Sale).order_by(Sale.created_at.desc(), Sale.id.desc()).limit(5))
    return dict(store_name=shop.store_name, days=days, products=db.scalar(active),
                low=db.scalar(active.where(Product.stock <= Product.min_stock)),
                recent=[summary(s) for s in recent])
