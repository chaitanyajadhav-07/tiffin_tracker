from io import BytesIO
from openpyxl import load_workbook


def _mk_customer(client, name, m=50, n=60, phone="9876543210", address="Sector 12"):
    res = client.post(
        "/customers",
        json={
            "customer_name": name,
            "phone": phone,
            "address": address,
            "morning_price": m,
            "night_price": n,
        },
    )
    assert res.status_code == 201
    return res.json()


def _save_tiffin(client, d, cid, mq, nq):
    res = client.put(
        f"/tiffin?date={d}",
        json={"entries": [{"customer_id": cid, "morning_quantity": mq, "night_quantity": nq}]},
    )
    assert res.status_code == 200
    return res.json()


def test_pdf_and_excel_exports(auth_client):
    c1 = _mk_customer(auth_client, "Export Ananya", 50, 60)
    c2 = _mk_customer(auth_client, "Export Vikram", 45, 55, phone=None, address=None)

    _save_tiffin(auth_client, "2024-08-01", c1["id"], 1, 1)  # 110
    auth_client.put(
        f"/customers/{c1['id']}",
        json={"customer_name": "Export Ananya", "morning_price": 55, "night_price": 65},
    )
    _save_tiffin(auth_client, "2024-08-02", c1["id"], 2, 0)  # 110 -> total 220
    _save_tiffin(auth_client, "2024-08-02", c2["id"], 0, 1)  # 55

    auth_client.post(
        "/payments",
        json={
            "customer_id": c1["id"],
            "amount": 100,
            "payment_date": "2024-08-05",
            "payment_method": "UPI",
            "notes": "Part payment",
            "billing_month": "2024-08",
        },
    )

    # Individual customer PDF (via /billing and /reports)
    pdf1 = auth_client.get(f"/billing/{c1['id']}/pdf?year=2024&month=8")
    assert pdf1.status_code == 200
    assert pdf1.headers["content-type"] == "application/pdf"
    assert pdf1.content.startswith(b"%PDF-")

    pdf2 = auth_client.get(f"/reports/customer/{c2['id']}/pdf?year=2024&month=8")
    assert pdf2.status_code == 200
    assert pdf2.content.startswith(b"%PDF-")

    # Empty month PDF should still succeed cleanly
    empty_pdf = auth_client.get(f"/billing/{c2['id']}/pdf?year=2024&month=7")
    assert empty_pdf.status_code == 200
    assert empty_pdf.content.startswith(b"%PDF-")

    # Monthly summary PDF
    sum_pdf = auth_client.get("/billing/export/pdf?year=2024&month=8")
    assert sum_pdf.status_code == 200
    assert sum_pdf.content.startswith(b"%PDF-")
    assert auth_client.get("/reports/monthly/pdf?year=2024&month=8").status_code == 200

    # Monthly Excel workbook
    xlsx_res = auth_client.get("/billing/export/excel?year=2024&month=8")
    assert xlsx_res.status_code == 200
    assert "spreadsheetml" in xlsx_res.headers["content-type"]

    wb = load_workbook(BytesIO(xlsx_res.content))
    assert wb.sheetnames == ["Monthly Summary", "Daily Register", "Payments"]

    ws_daily = wb["Daily Register"]
    # Header + 3 records + Total row = 5 rows
    assert ws_daily.max_row == 5
    assert ws_daily.cell(row=5, column=1).value == "Total"
    assert ws_daily.cell(row=5, column=3).value == 3  # morning qty total
    assert ws_daily.cell(row=5, column=5).value == 2  # night qty total
    assert ws_daily.cell(row=5, column=7).value == 275.0  # 220 + 55

    ws_pay = wb["Payments"]
    assert ws_pay.max_row == 3  # Header + 1 payment + Total
    assert ws_pay.cell(row=2, column=2).value == "Export Ananya"
    assert ws_pay.cell(row=3, column=3).value == 100.0


def test_dashboard_yearly_outstanding_and_calendar(auth_client):
    c = _mk_customer(auth_client, "Report Kabir", 60, 70)
    _save_tiffin(auth_client, "2023-06-10", c["id"], 1, 1)  # 130
    _save_tiffin(auth_client, "2023-06-11", c["id"], 2, 0)  # 120 -> June total 250
    auth_client.post(
        "/payments",
        json={"customer_id": c["id"], "amount": 90, "payment_date": "2023-06-12", "payment_method": "Cash", "billing_month": "2023-06"},
    )

    dash = auth_client.get("/reports/dashboard?date=2023-06-10")
    assert dash.status_code == 200
    d = dash.json()
    assert d["today"]["morning_quantity"] == 1
    assert d["today"]["night_quantity"] == 1
    assert d["today"]["revenue"] == 130
    assert d["month"]["revenue_generated"] == 250
    assert d["month"]["amount_collected"] == 90
    assert d["month"]["pending"] == 160
    assert d["month"]["payment_methods"]["Cash"] == 90

    yearly = auth_client.get("/reports/yearly?year=2023")
    assert yearly.status_code == 200
    y = yearly.json()
    assert len(y["months"]) == 12
    june = y["months"][5]
    assert june["billing_month"] == "2023-06"
    assert june["revenue_generated"] == 250
    assert june["amount_collected"] == 90
    assert june["pending"] == 160

    out = auth_client.get("/reports/outstanding?only_due=true").json()
    kabir_row = next(r for r in out["customers"] if r["customer_id"] == c["id"])
    assert kabir_row["outstanding"] == 160

    cal = auth_client.get("/tiffin/calendar?year=2023&month=6").json()
    assert cal["days"]["2023-06-10"] == {"morning": 1, "night": 1, "customers": 1}
    assert cal["days"]["2023-06-11"] == {"morning": 2, "night": 0, "customers": 1}
