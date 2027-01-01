"""Optional demo-only fixture. Leaves every existing product untouched."""
from decimal import Decimal
from sqlalchemy import select

from app.db import SessionLocal, engine
from app.models import ActivityLog, Category, Product, User

SAMPLES = [
    ("Dairy", "Aavin Milk 500 ml", "30", 24),
    ("Bakery", "Whole Wheat Bread", "40", 14),
    ("Beverages", "Filter Coffee 100 g", "95", 4),
    ("Dairy", "Plain Curd 200 g", "22", 16),
    ("Fruits", "Banana Pack", "35", 9),
    ("Frozen Foods", "Green Peas 200 g", "48", 10),
    ("Grocery", "Ponni Rice 1 kg", "72", 25),
    ("Grocery", "Sugar 1 kg", "50", 5),
    ("Household", "Dish Wash Bar", "20", 30),
    ("Personal Care", "Bath Soap", "38.50", 18),
    ("Snacks", "Butter Biscuits", "25", 15),
    ("Vegetables", "Tomato Pack 500 g", "24", 0),
]


def seed():
    if engine.url.database != "supermarket_demo":
        raise SystemExit("Only use this on supermarket_demo")
    with SessionLocal.begin() as db:
        if db.scalar(select(Product.id).limit(1)) is not None:
            print("Catalogue already populated. Nothing changed.")
            return
        admin = db.scalars(select(User).filter_by(username="admin", role="admin", active=True)).one()
        categories = {row.name: row.id for row in db.scalars(select(Category))}
        for index, (category, name, price, stock) in enumerate(SAMPLES, start=10001):
            item = Product(category_id=categories[category], name=name, barcode=str(index),
                           price=Decimal(price), stock=stock, min_stock=5)
            db.add(item)
            db.flush()
            db.add(ActivityLog(actor_id=admin.id, action="SEED_DEMO_PRODUCT",
                               entity_type="product", entity_id=item.id,
                               safe_details={"opening_stock": stock}))
    print("Added", len(SAMPLES), "sample products")


if __name__ == "__main__":
    seed()
