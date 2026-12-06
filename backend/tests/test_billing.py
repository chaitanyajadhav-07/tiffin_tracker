import os, tempfile
os.environ["DATABASE_URL"] = f"sqlite:///{tempfile.mkdtemp()}/test.db"
os.environ["SECRET_KEY"] = "test-secret"

import pytest
from fastapi.testclient import TestClient
from app.main import app


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as c:
        token = c.post("/auth/login", json={"email": "mom@tiffintrack.local", "password": "tiffin123"}).json()["token"]
        c.headers["Authorization"] = f"Bearer {token}"
        yield c


def mk(client, name, m, n):
    return client.post("/customers", json={"customer_name": name, "morning_price": m, "night_price": n}).json()


def save(client, d, cid, mq, nq):
    return client.put(f"/tiffin?date={d}", json={"entries": [{"customer_id": cid, "morning_quantity": mq, "night_quantity": nq}]})


def test_requires_login():
    with TestClient(app) as c:
        assert c.get("/customers").status_code == 401


def test_daily_amount_and_bill(client):
    c = mk(client, "Rahul", 50, 60)
    r = save(client, "2026-12-01", c["id"], 1, 1).json()
    assert r["rows"][0]["daily_amount"] == 110
    save(client, "2026-12-02", c["id"], 2, 0)
    b = client.get(f"/billing/{c['id']}?year=2026&month=12").json()
    assert (b["morning_quantity"], b["night_quantity"]) == (3, 1)
    assert b["morning_amount"] == 150 and b["night_amount"] == 60
    assert b["total_bill"] == 210 and b["balance"] == 210


def test_price_change_does_not_alter_past_bill(client):
    c = mk(client, "Sita", 50, 60)
    save(client, "2026-11-10", c["id"], 2, 2)
    client.put(f"/customers/{c['id']}", json={"customer_name": "Sita", "morning_price": 70, "night_price": 80})
    save(client, "2026-11-11", c["id"], 1, 1)
    b = client.get(f"/billing/{c['id']}?year=2026&month=11").json()
    assert b["total_bill"] == 220 + 150          # 2*50+2*60 + 70+80
    assert len(b["morning_lines"]) == 2          # two different rates shown separately
    # editing the old day keeps its old price
    save(client, "2026-11-10", c["id"], 3, 2)
    b = client.get(f"/billing/{c['id']}?year=2026&month=11").json()
    assert b["total_bill"] == (3 * 50 + 2 * 60) + 150


def test_no_duplicate_rows_on_resave(client):
    c = mk(client, "Amit", 40, 40)
    save(client, "2026-12-05", c["id"], 1, 0)
    save(client, "2026-12-05", c["id"], 2, 1)
    b = client.get(f"/billing/{c['id']}?year=2026&month=12").json()
    assert len(b["daily"]) == 1 and b["total_bill"] == 120


def test_zero_quantities_remove_record(client):
    c = mk(client, "Zero", 40, 40)
    save(client, "2026-12-06", c["id"], 1, 1)
    save(client, "2026-12-06", c["id"], 0, 0)
    assert client.get(f"/billing/{c['id']}?year=2026&month=12").json()["daily"] == []


def test_inactive_hidden_from_entry_but_bill_kept(client):
    c = mk(client, "Gone", 50, 50)
    save(client, "2026-10-03", c["id"], 1, 1)
    client.patch(f"/customers/{c['id']}/status", json={"status": "Inactive"})
    names = [r["customer_name"] for r in client.get("/tiffin?date=2026-12-07").json()["rows"]]
    assert "Gone" not in names
    old = [r["customer_name"] for r in client.get("/tiffin?date=2026-10-03").json()["rows"]]
    assert "Gone" in old                                     # old day still editable
    assert client.get(f"/billing/{c['id']}?year=2026&month=10").json()["total_bill"] == 100
    assert save(client, "2026-12-07", c["id"], 1, 0).status_code == 400


def test_validation(client):
    c = mk(client, "Val", 10, 10)
    assert save(client, "2026-12-08", c["id"], -1, 0).status_code == 422
    assert client.post("/customers", json={"customer_name": "X", "morning_price": -5, "night_price": 1}).status_code == 422
    dup = {"entries": [{"customer_id": c["id"], "morning_quantity": 1, "night_quantity": 0}] * 2}
    assert client.put("/tiffin?date=2026-12-08", json=dup).status_code == 422
