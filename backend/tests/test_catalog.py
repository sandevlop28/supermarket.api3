"""Integration tests use a dedicated MySQL schema and roll back all fixture rows."""
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, select, text
from sqlalchemy.engine import make_url
from sqlalchemy.orm import Session

from app.config import settings
from app.db import Base, get_db
from app.main import app
from app.models import ActivityLog, Category, Employee, User
from app.security import hash_password


@pytest.fixture(scope="module")
def database():
    url = make_url(settings.TEST_DATABASE_URL)
    if url.database != "supermarket_demo_test" or url.database == make_url(settings.DATABASE_URL).database:
        pytest.fail("Expected an isolated supermarket_demo_test schema")
    engine = create_engine(url)
    with engine.connect() as conn:
        assert conn.scalar(text("SELECT DATABASE()")) == "supermarket_demo_test"
    Base.metadata.create_all(engine)
    yield engine
    engine.dispose()


@pytest.fixture
def context(database):
    with database.connect() as conn:
        outer = conn.begin()

        def session():
            return Session(bind=conn, expire_on_commit=False, join_transaction_mode="create_savepoint")

        def override():
            with session() as db:
                yield db

        suffix = uuid4().hex
        with session() as db:
            employee = Employee(full_name="API test")
            category = Category(name="Test " + suffix)
            db.add_all([category, employee])
            db.flush()
            credentials = {"username": suffix, "password": uuid4().hex}
            db.add(User(username=suffix, employee_id=employee.id, role="admin",
                        password_hash=hash_password(credentials["password"])))
            db.commit()
        app.dependency_overrides[get_db] = override
        try:
            with TestClient(app) as client:
                yield client, credentials, category.id, conn
        finally:
            app.dependency_overrides.pop(get_db)
            outer.rollback()


def login(client, credentials):
    response = client.post("/api/auth/login", json=credentials)
    assert response.status_code == 200
    client.headers["Authorization"] = "Bearer " + response.json()["access_token"]


def test_access(context):
    client, credentials, _, _ = context
    assert client.get("/api/health").json() == {"status": "ok"}
    for path in ["categories", "products", "inventory/low-stock"]:
        assert client.get("/api/" + path).status_code == 401
    assert client.post("/api/auth/login", json={**credentials, "password": "incorrect"}).status_code == 401
    login(client, credentials)
    me = client.get("/api/auth/me")
    assert me.status_code == 200 and "password_hash" not in me.json()
    assert client.post("/api/auth/logout").status_code == 204
    assert client.get("/api/products").status_code == 401


def test_catalogue(context):
    client, credentials, category, conn = context
    login(client, credentials)
    assert category in [c["id"] for c in client.get("/api/categories").json()]
    url = "/api/products"
    body = dict(category_id=category, name="Aavin Milk", barcode="00"+uuid4().hex,
                price="30.00", min_stock=5)
    for invalid in [dict(price=-50), dict(price="5.555"), dict(stock=1),
                    dict(category_id=2**63-1), dict(name="  "), dict(min_stock=-10)]:
        assert client.post(url, json={**body, **invalid}).status_code == 422
    response = client.post(url, json=body)
    assert response.status_code == 201 and response.json()["stock"] == 0
    pid = response.json()["id"]
    item = f"{url}/{pid}"
    assert client.post(url, json=body).status_code == 409
    assert client.get(item).json()["barcode"] == body["barcode"]
    assert client.get(url + "/9223372036854775807").status_code == 404

    def ids(path=url, **params):
        r = client.get(path, params=params)
        assert r.status_code == 200
        return [p["id"] for p in r.json()]

    for term in ["aavin", body["barcode"]]:
        assert ids(q=term, category_id=category) == [pid]
    assert ids(q="%", category_id=category) == []
    assert ids(category_id=category, limit=1, page=2) == []
    for changes in [{}, {"price": None}, {"stock": 99}, {"min_stock": -1}]:
        assert client.patch(item, json=changes).status_code == 422
    assert client.patch(item, json={"price": "35.50"}).json()["price"] == "35.50"

    low = "/api/inventory/low-stock"
    assert pid in ids(low)
    for qty in [0, -1, 0.5, True]:
        assert client.post(item + "/stock", json={"quantity": qty}).status_code == 422
    assert client.post(item + "/stock", json={"quantity": 5}).json()["stock"] == 5
    assert pid in ids(low)
    assert client.post(item + "/stock", json={"quantity": 1}).json()["stock"] == 6
    assert pid not in ids(low)
    assert client.post(item + "/stock", json={"quantity": 2147483647}).status_code == 422
    assert client.patch(item, json={"active": False, "min_stock": 10}).status_code == 200
    assert pid not in ids(low) and ids(category_id=category) == []
    assert ids(active=False, category_id=category) == [pid]
    assert client.post(item + "/stock", json={"quantity": 1}).status_code == 409
    logs = conn.scalars(select(ActivityLog.safe_details).where(
        ActivityLog.entity_id == pid, ActivityLog.entity_type == "product",
        ActivityLog.action == "ADD_STOCK").order_by(ActivityLog.id)).all()
    assert logs == [{"before": 0, "added": 5, "after": 5}, {"before": 5, "added": 1, "after": 6}]
