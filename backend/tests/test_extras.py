from io import BytesIO
from openpyxl import load_workbook


def test_extra_bhaji_chapati_in_daily_billing_and_exports(auth_client):
    c = auth_client.post(
        "/customers",
        json={"customer_name": "Extra Rohan", "morning_price": 50, "night_price": 60},
    ).json()

    # Day 1: 1M + 1N + Extra Bhaji & 2 Chapati (Rs. 30) = 140
    res = auth_client.put(
        "/tiffin?date=2025-09-01",
        json={
            "entries": [
                {
                    "customer_id": c["id"],
                    "morning_quantity": 1,
                    "night_quantity": 1,
                    "extra_amount": 30,
                    "extra_note": "Extra Bhaji, 2 Chapati",
                }
            ]
        },
    )
    assert res.status_code == 200
    day1 = res.json()
    assert day1["rows"][0]["extra_amount"] == 30
    assert day1["rows"][0]["extra_note"] == "Extra Bhaji, 2 Chapati"
    assert day1["rows"][0]["daily_amount"] == 140
    assert day1["totals"]["extra_amount"] == 30
    assert day1["totals"]["amount"] == 140

    # Day 2: 0M + 0N + Extra Chapati (Rs. 15) should still be saved
    res2 = auth_client.put(
        "/tiffin?date=2025-09-02",
        json={
            "entries": [
                {
                    "customer_id": c["id"],
                    "morning_quantity": 0,
                    "night_quantity": 0,
                    "extra_amount": 15,
                    "extra_note": "Extra Chapati",
                }
            ]
        },
    )
    assert res2.status_code == 200
    assert res2.json()["rows"][0]["daily_amount"] == 15

    # Billing reflects both regular + extra amounts
    bill = auth_client.get(f"/billing/{c['id']}?year=2025&month=9").json()
    assert bill["extra_amount"] == 45
    assert bill["total_bill"] == 155
    assert bill["daily"][0]["extra_amount"] == 30
    assert bill["daily"][0]["extra_note"] == "Extra Bhaji, 2 Chapati"
    assert bill["daily"][1]["extra_amount"] == 15

    # Monthly summary, dashboard, yearly, outstanding all include extras
    monthly = auth_client.get("/billing?year=2025&month=9").json()
    assert monthly["totals"]["extra_amount"] == 45
    assert monthly["totals"]["revenue_generated"] == 155

    dash = auth_client.get("/reports/dashboard?date=2025-09-01").json()
    assert dash["today"]["revenue"] == 140
    assert dash["month"]["revenue_generated"] == 155

    # PDF and Excel include extras cleanly
    pdf_res = auth_client.get(f"/billing/{c['id']}/pdf?year=2025&month=9")
    assert pdf_res.status_code == 200
    assert pdf_res.content.startswith(b"%PDF-")

    xlsx_res = auth_client.get("/billing/export/excel?year=2025&month=9")
    assert xlsx_res.status_code == 200
    wb = load_workbook(BytesIO(xlsx_res.content))
    ws_daily = wb["Daily Register"]
    assert ws_daily.cell(row=2, column=8).value == 30.0
    assert ws_daily.cell(row=2, column=9).value == "Extra Bhaji, 2 Chapati"
    assert ws_daily.cell(row=4, column=8).value == 45.0  # Total extra

    # Clearing extra on Day 2 (0/0/0) removes that record
    auth_client.put(
        "/tiffin?date=2025-09-02",
        json={"entries": [{"customer_id": c["id"], "morning_quantity": 0, "night_quantity": 0, "extra_amount": 0}]},
    )
    bill_after = auth_client.get(f"/billing/{c['id']}?year=2025&month=9").json()
    assert len(bill_after["daily"]) == 1
    assert bill_after["total_bill"] == 140
