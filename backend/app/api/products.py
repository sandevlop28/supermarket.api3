from typing import Annotated

from fastapi import APIRouter, Depends, Path, Query
from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.db import get_db
from app.dependencies import require_admin
from app.models import Product, User
from app.schemas.product import ProductCreate, ProductResponse, ProductUpdate, StockAddition
from app.services.catalog import edit_product, find_product, receive_stock

router = APIRouter(tags=["Products"], dependencies=[Depends(require_admin)])
Db = Annotated[Session, Depends(get_db)]
Admin = Annotated[User, Depends(require_admin)]
ProductId = Annotated[int, Path(gt=0, le=2**63 - 1)]


@router.get("/products", response_model=list[ProductResponse])
def list_products(
    db: Db,
    q: str = Query("", max_length=150),
    active: bool | None = True,
    category_id: int | None = Query(None, gt=0, le=2**63 - 1),
    page: int = Query(1, ge=1, le=1_000_000),
    limit: int = Query(50, ge=1, le=100),
):
    stmt = select(Product)
    if active is not None:
        stmt = stmt.where(Product.active == active)
    if category_id is not None:
        stmt = stmt.where(Product.category_id == category_id)
    term = q.strip()
    if term:
        stmt = stmt.where(or_(Product.name.icontains(term, autoescape=True),
                              Product.barcode == term))
    stmt = stmt.order_by(Product.name, Product.id).offset((page - 1) * limit).limit(limit)
    return db.scalars(stmt).all()


@router.get("/products/{product_id}", response_model=ProductResponse)
def get_product(product_id: ProductId, db: Db):
    return find_product(db, product_id)


@router.post("/products", response_model=ProductResponse, status_code=201)
def create_product(data: ProductCreate, db: Db, admin: Admin):
    return edit_product(db, admin.id, data.model_dump())


@router.patch("/products/{product_id}", response_model=ProductResponse)
def update_product(product_id: ProductId, data: ProductUpdate, db: Db, admin: Admin):
    return edit_product(db, admin.id, data.model_dump(exclude_unset=True), product_id)


@router.post("/products/{product_id}/stock", response_model=ProductResponse, tags=["Inventory"])
def add_stock(product_id: ProductId, data: StockAddition, db: Db, admin: Admin):
    return receive_stock(db, admin.id, product_id, data.quantity)


@router.get("/inventory/low-stock", response_model=list[ProductResponse], tags=["Inventory"])
def low_stock(db: Db):
    stmt = select(Product).where(
        Product.active.is_(True), Product.stock <= Product.min_stock
    ).order_by(Product.stock, Product.name, Product.id)
    return db.scalars(stmt).all()
