"""Run from backend with python -m tests.browser_demo after npm run build."""
import os
import secrets
import subprocess
import threading
import time
import urllib.request
from pathlib import Path

import uvicorn
from sqlalchemy import create_engine
from sqlalchemy.engine import make_url
from sqlalchemy.orm import Session

from app.config import settings
from app.db import Base, get_db
from app.main import app
from app.models import Category, Employee, Setting, User
from app.security import hash_password


def run():
    url = make_url(settings.TEST_DATABASE_URL)
    assert url.database == "supermarket_demo_test" and url != make_url(settings.DATABASE_URL)
    engine = create_engine(url)
    Base.metadata.create_all(engine)
    front = Path(__file__).resolve().parents[2] / "frontend"
    password = secrets.token_urlsafe(24)
    name = secrets.token_hex(6)
    with engine.connect() as conn:
        tx = conn.begin()
        lock = threading.Lock()

        def override():
            with lock, Session(bind=conn, expire_on_commit=False,
                               join_transaction_mode="create_savepoint") as db:
                yield db

        app.dependency_overrides[get_db] = override
        with Session(bind=conn, join_transaction_mode="create_savepoint") as db:
            emp = Employee(full_name="Store Test")
            db.add_all([emp, Category(name="Dairy "+name)])
            if not db.get(Setting, 1):
                db.add(Setting(store_name="Santhosh Supermarket", address="Chennai"))
            db.flush()
            db.add(User(employee_id=emp.id, username=name, password_hash=hash_password(password)))
            db.commit()
        server = uvicorn.Server(uvicorn.Config(app, host="127.0.0.1", port=18361,
                                               log_level="error"))
        thread = threading.Thread(target=server.run, daemon=True)
        thread.start()
        ui = subprocess.Popen(["node","node_modules/vite/bin/vite.js","preview","--host",
                               "127.0.0.1","--port","15361","--strictPort"], cwd=front,
                              env={**os.environ, "DEMO_API":"http://127.0.0.1:18361"})
        try:
            for _ in range(60):
                if ui.poll() is not None or not thread.is_alive():
                    raise RuntimeError("Local test ports unavailable")
                try:
                    if server.started and urllib.request.urlopen("http://127.0.0.1:15361/api/health",timeout=1).status == 200:
                        break
                except OSError:
                    pass
                time.sleep(.2)
            else:
                raise RuntimeError("Test app did not start")
            subprocess.run(["node","smoke.mjs"],check=True,cwd=front,
                           env={**os.environ,"TEST_LOGIN":name,"TEST_PASS":password})
        finally:
            ui.terminate()
            ui.wait(timeout=10)
            server.should_exit=True
            thread.join(timeout=10)
            app.dependency_overrides.pop(get_db)
            tx.rollback()


if __name__ == "__main__":
    run()
