def _mk_customer(client, name, m=50, n=60):
    res = client.post("/customers", json={"customer_name": name, "morning_price": m, "night_price": n})
    assert res.status_code == 201
    return res.json()


def _save_tiffin(client, d, cid, mq, nq):
    res = client.put(
        f"/tiffin?date={d}",
        json={"entries": [{"customer_id": cid, "morning_quantity": mq, "night_quantity": nq}]},
    )
    assert res.status_code == 200
    return res.json()


def test_create_list_update_delete_payment(auth_client):
    c = _mk_customer(auth_client, "PayTest Priya", 50, 60)
    _save_tiffin(auth_client, "2025-03-01", c["id"], 2, 1)  # 100 + 60 = 160
    _save_tiffin(auth_client, "2025-03-02", c["id"], 1, 1)  # 50 + 60 = 110 -> total 270

    # Create payment
    p1 = auth_client.post(
        "/payments",
        json={
            "customer_id": c["id"],
            "amount": 150,
            "payment_date": "2025-03-05",
            "payment_method": "UPI",
            "notes": "GPay advance",
            "billing_month": "2025-03",
        },
    )
    assert p1.status_code == 201
    p1_data = p1.json()
    assert p1_data["amount"] == 150
    assert p1_data["customer_name"] == "PayTest Priya"
    assert p1_data["payment_method"] == "UPI"

    # Bill reflects payment
    bill = auth_client.get(f"/billing/{c['id']}?year=2025&month=3").json()
    assert bill["total_bill"] == 270
    assert bill["amount_paid"] == 150
    assert bill["balance"] == 120
    assert len(bill["payments"]) == 1

    # Update payment
    upd = auth_client.put(
        f"/payments/{p1_data['id']}",
        json={"amount": 200, "payment_method": "Cash", "notes": "Updated to cash"},
    )
    assert upd.status_code == 200
    assert upd.json()["amount"] == 200
    assert upd.json()["payment_method"] == "Cash"

    bill2 = auth_client.get(f"/billing/{c['id']}?year=2025&month=3").json()
    assert bill2["amount_paid"] == 200
    assert bill2["balance"] == 70

    # List payments with filters
    lst = auth_client.get(f"/payments?customer_id={c['id']}&year=2025&month=3").json()
    assert lst["count"] == 1
    assert lst["total_amount"] == 200

    # Get single payment
    got = auth_client.get(f"/payments/{p1_data['id']}")
    assert got.status_code == 200
    assert got.json()["notes"] == "Updated to cash"

    # Delete payment
    deleted = auth_client.delete(f"/payments/{p1_data['id']}")
    assert deleted.status_code == 200
    assert auth_client.get(f"/payments/{p1_data['id']}").status_code == 404

    bill3 = auth_client.get(f"/billing/{c['id']}?year=2025&month=3").json()
    assert bill3["amount_paid"] == 0
    assert bill3["balance"] == 270


def test_payment_idempotency_key(auth_client):
    c = _mk_customer(auth_client, "PayTest Idem", 40, 40)
    _save_tiffin(auth_client, "2025-04-10", c["id"], 2, 2)  # 160

    payload = {
        "customer_id": c["id"],
        "amount": 100,
        "payment_date": "2025-04-11",
        "payment_method": "Cash",
        "billing_month": "2025-04",
        "idempotency_key": "idem-key-001",
    }
    r1 = auth_client.post("/payments", json=payload)
    r2 = auth_client.post("/payments", json=payload)
    assert r1.status_code == 201
    assert r2.status_code == 200
    assert r1.json()["id"] == r2.json()["id"]

    bill = auth_client.get(f"/billing/{c['id']}?year=2025&month=4").json()
    assert bill["amount_paid"] == 100
    assert bill["balance"] == 60


def test_overall_outstanding_across_months_and_history(auth_client):
    c = _mk_customer(auth_client, "PayTest MultiMonth", 50, 50)
    _save_tiffin(auth_client, "2025-01-15", c["id"], 2, 0)  # Jan bill = 100
    _save_tiffin(auth_client, "2025-02-15", c["id"], 3, 1)  # Feb bill = 200
    auth_client.post(
        "/payments",
        json={"customer_id": c["id"], "amount": 50, "billing_month": "2025-01", "payment_method": "Cash"},
    )
    auth_client.post(
        "/payments",
        json={"customer_id": c["id"], "amount": 120, "billing_month": "2025-02", "payment_method": "UPI"},
    )

    feb_bill = auth_client.get(f"/billing/{c['id']}?year=2025&month=2").json()
    assert feb_bill["balance"] == 80
    assert feb_bill["overall_outstanding"] == (100 - 50) + (200 - 120)

    hist = auth_client.get(f"/customers/{c['id']}/history").json()
    assert [m["month"] for m in hist["months"]] == ["2025-02", "2025-01"]
    assert hist["months"][0]["balance"] == 80
    assert hist["months"][1]["balance"] == 50


def test_payment_validation(auth_client):
    c = _mk_customer(auth_client, "PayTest Val", 50, 50)
    assert auth_client.post(
        "/payments",
        json={"customer_id": c["id"], "amount": 0, "billing_month": "2025-05"},
    ).status_code == 422
    assert auth_client.post(
        "/payments",
        json={"customer_id": c["id"], "amount": -10, "billing_month": "2025-05"},
    ).status_code == 422
    assert auth_client.post(
        "/payments",
        json={"customer_id": c["id"], "amount": 50, "billing_month": "2025-13"},
    ).status_code == 422
    assert auth_client.post(
        "/payments",
        json={"customer_id": c["id"], "amount": 50, "billing_month": "2025-05", "payment_method": "Bitcoin"},
    ).status_code == 422
    assert auth_client.post(
        "/payments",
        json={"customer_id": 999999, "amount": 50, "billing_month": "2025-05"},
    ).status_code == 404
    assert auth_client.get("/payments?month=5").status_code == 422
