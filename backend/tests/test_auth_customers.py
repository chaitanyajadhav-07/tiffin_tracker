from fastapi.testclient import TestClient
from app.main import app


def test_health_and_auth_flow():
    with TestClient(app) as c:
        assert c.get("/health").json() == {"status": "ok"}

        bad = c.post("/auth/login", json={"email": "mom@tiffintrack.local", "password": "wrong"})
        assert bad.status_code == 401

        login = c.post("/auth/login", json={"email": "mom@tiffintrack.local", "password": "tiffin123"})
        assert login.status_code == 200
        token = login.json()["token"]
        headers = {"Authorization": f"Bearer {token}"}

        me = c.get("/auth/me", headers=headers)
        assert me.status_code == 200
        assert me.json()["email"] == "mom@tiffintrack.local"

        # Change password & verify, then change back
        assert c.post(
            "/auth/change-password",
            headers=headers,
            json={"old_password": "wrong", "new_password": "newpass123"},
        ).status_code == 400

        assert c.post(
            "/auth/change-password",
            headers=headers,
            json={"old_password": "tiffin123", "new_password": "newpass123"},
        ).status_code == 200

        assert c.post("/auth/login", json={"email": "mom@tiffintrack.local", "password": "tiffin123"}).status_code == 401
        new_tok = c.post("/auth/login", json={"email": "mom@tiffintrack.local", "password": "newpass123"}).json()["token"]

        assert c.post(
            "/auth/change-password",
            headers={"Authorization": f"Bearer {new_tok}"},
            json={"old_password": "newpass123", "new_password": "tiffin123"},
        ).status_code == 200


def test_customer_search_and_delete_constraints(auth_client):
    # Blank phone/address normalized to None
    c1 = auth_client.post(
        "/customers",
        json={"customer_name": "  Meera  ", "phone": "   ", "address": "", "morning_price": 45, "night_price": 55},
    ).json()
    assert c1["customer_name"] == "Meera"
    assert c1["phone"] is None
    assert c1["address"] is None

    # Search filter
    found = auth_client.get("/customers?search=meer&status=Active").json()
    assert any(x["id"] == c1["id"] for x in found)

    # Delete customer with no records/payments succeeds
    assert auth_client.delete(f"/customers/{c1['id']}").status_code == 200
    assert auth_client.get(f"/customers/{c1['id']}").status_code == 404

    # Customer with records cannot be deleted (409 Conflict)
    c2 = auth_client.post(
        "/customers",
        json={"customer_name": "Protected Customer", "morning_price": 50, "night_price": 50},
    ).json()
    auth_client.put(
        "/tiffin?date=2025-07-01",
        json={"entries": [{"customer_id": c2["id"], "morning_quantity": 1, "night_quantity": 0}]},
    )
    assert auth_client.delete(f"/customers/{c2['id']}").status_code == 409
