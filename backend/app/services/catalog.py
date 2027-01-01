from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models import ActivityLog, Category, Product

MAX_STOCK = 2_147_483_647


def find_product(db: Session, product_id: int, *, lock=False) -> Product:
    stmt = select(Product).where(Product.id == product_id)
    if lock:
        stmt = stmt.with_for_update()
    product = db.scalar(stmt)
    if product is None:
        raise HTTPException(404, "Product not found")
    return product


def save_product(db, product, actor_id, action, details):
    """Commit the write and its audit entry together."""
    try:
        db.add(product)
        db.flush()
        db.add(ActivityLog(actor_id=actor_id, action=action,
                           entity_type="product", entity_id=product.id,
                           safe_details=details))
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        if exc.orig.args[0] == 1062:
            raise HTTPException(409, "Barcode already exists") from exc
        raise
    except Exception:
        db.rollback()
        raise
    return product


def edit_product(db, actor_id, fields, product_id=None):
    if "category_id" in fields and db.get(Category, fields["category_id"]) is None:
        raise HTTPException(422, "Unknown category")
    if product_id is None:
        product = Product(**fields)
        action = "CREATE_PRODUCT"
    else:
        product = find_product(db, product_id, lock=True)
        for key, value in fields.items():
            setattr(product, key, value)
        action = "DEACTIVATE_PRODUCT" if fields.get("active") is False else "UPDATE_PRODUCT"
    return save_product(db, product, actor_id, action, {"fields": sorted(fields)})


def receive_stock(db, actor_id, product_id, quantity):
    # Lock the row until commit so simultaneous deliveries cannot overwrite each other.
    product = find_product(db, product_id, lock=True)
    if not product.active:
        raise HTTPException(409, "Cannot receive stock for an inactive product")
    before = product.stock
    if before + quantity > MAX_STOCK:
        raise HTTPException(422, "Stock exceeds the allowed maximum")
    product.stock += quantity
    return save_product(db, product, actor_id, "ADD_STOCK",
                        {"before": before, "added": quantity, "after": product.stock})
