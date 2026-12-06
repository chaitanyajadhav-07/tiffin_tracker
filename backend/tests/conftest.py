import os
import tempfile

os.environ["DATABASE_URL"] = f"sqlite:///{tempfile.mkdtemp()}/test_suite.db"
os.environ["SECRET_KEY"] = "test-secret-key-at-least-32-bytes-long"

import pytest
from fastapi.testclient import TestClient
from app.database import Base, SessionLocal, engine
from app.main import app
from app.models import Customer, Payment, TiffinRecord

Base.metadata.create_all(bind=engine)


@pytest.fixture(scope="module", autouse=True)
def _clean_tables():
    """Ensure each test module starts with no leftover customers/records/payments."""
    with SessionLocal() as db:
        db.query(Payment).delete()
        db.query(TiffinRecord).delete()
        db.query(Customer).delete()
        db.commit()
    yield


@pytest.fixture(scope="session")
def auth_client():
    with TestClient(app) as c:
        res = c.post("/auth/login", json={"email": "mom@tiffintrack.local", "password": "tiffin123"})
        assert res.status_code == 200
        token = res.json()["token"]
        c.headers["Authorization"] = f"Bearer {token}"
        yield c
