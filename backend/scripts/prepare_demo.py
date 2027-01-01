"""Local interactive setup. Never reset an existing password."""
from app.db import SessionLocal, engine
from app.models import Setting, User
from scripts.create_admin import create_admin
from scripts.seed_categories import seed_categories
from scripts.seed_demo import seed
from sqlalchemy import select


def prepare():
    if engine.url.database != "supermarket_demo":
        raise SystemExit("Check DATABASE_URL. Expected supermarket_demo.")
    with SessionLocal() as db:
        missing = db.scalar(select(User.id).where(User.username == "admin")) is None
    if missing:
        create_admin()
    with SessionLocal() as db:
        admin = db.scalar(select(User).where(User.username == "admin"))
        if not admin or not admin.active or admin.role != "admin" or not db.get(Setting, 1):
            raise SystemExit("Admin or store setup incomplete. Check scripts.create_admin.")
    seed_categories()
    seed()
    print("Store ready. Sign in as admin.")


if __name__ == "__main__":
    prepare()
