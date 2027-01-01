from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError

from app.db import SessionLocal, engine
from app.models import Category


CATEGORIES = [
    "Grocery",
    "Dairy",
    "Beverages",
    "Snacks",
    "Bakery",
    "Fruits",
    "Vegetables",
    "Personal Care",
    "Household",
    "Frozen Foods",
]


def seed_categories():

    if engine.url.database != "supermarket_demo":
        print("Incorrect database selected!")
        return

    db = SessionLocal()

    try:
        added_count = 0

        for name in CATEGORIES:

            existing_category = db.scalar(
                select(Category).where(
                    Category.name == name
                )
            )

            if existing_category:
                print(f"Already exists: {name}")
                continue

            category = Category(name=name)

            db.add(category)

            added_count += 1

        db.commit()

        print("Categories seeded successfully!")
        print("New categories added:", added_count)

    except SQLAlchemyError:
        db.rollback()
        print("Category creation failed!")
        raise

    finally:
        db.close()


if __name__ == "__main__":
    seed_categories()