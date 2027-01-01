from getpass import getpass

from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError

from app.db import SessionLocal, engine
from app.models import Employee, User, Setting
from app.security import hash_password


def create_admin():

    if engine.url.database != "supermarket_demo":
        print("Incorrect database selected!")
        return

    db = SessionLocal()

    try:
        existing_user = db.scalar(
            select(User).where(User.username == "admin")
        )

        if existing_user:
            print("Admin username already exists!")
            return

        password = getpass("Enter admin password: ")
        confirm_password = getpass("Confirm password: ")

        if len(password) < 12:
            print("Password must contain at least 12 characters.")
            return

        if password != confirm_password:
            print("Passwords do not match!")
            return

        # Create Employee
        employee = Employee(
            full_name="Santhosh",
            phone=None
        )

        db.add(employee)
        db.flush()

        # Create Admin User
        admin = User(
            employee_id=employee.id,
            username="admin",
            password_hash=hash_password(password),
            role="admin",
            active=True,
            token_version=1
        )

        db.add(admin)

        # Create Store Settings
        existing_settings = db.get(Setting, 1)

        if existing_settings is None:
            store_settings = Setting(
                id=1,
                store_name="Santhosh Supermarket",
                address="Chennai, Tamil Nadu",
                currency="INR",
                timezone="Asia/Kolkata",
                expiry_days=7,
                receipt_prefix="SM"
            )

            db.add(store_settings)

        db.commit()

        print("Admin created successfully!")
        print("Username: admin")
        print("Database: supermarket_demo")

    except SQLAlchemyError:
        db.rollback()
        print("Database error. Changes rolled back.")
        raise SystemExit(1)

    finally:
        db.close()


if __name__ == "__main__":
    create_admin()