"""PDF (ReportLab) and Excel (OpenPyXL) export generators."""
from calendar import month_name
from io import BytesIO
from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle
from sqlalchemy.orm import Session, joinedload
from ..models import Payment, TiffinRecord
from ..schemas import rupees
from .billing import all_bills, month_bounds, month_key

_HEADER_BG = colors.HexColor("#1F2937")
_ALT_ROW_BG = colors.HexColor("#F9FAFB")
_BORDER_COLOR = colors.HexColor("#D1D5DB")
_ACCENT_BG = colors.HexColor("#EEF2FF")


def _fmt_rs(value: float) -> str:
    return f"Rs. {value:,.2f}"


def _base_table_style(align_right_cols: tuple[int, ...] = (), has_total_row: bool = False) -> TableStyle:
    cmds = [
        ("BACKGROUND", (0, 0), (-1, 0), _HEADER_BG),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, 0), 9),
        ("BOTTOMPADDING", (0, 0), (-1, 0), 6),
        ("TOPPADDING", (0, 0), (-1, 0), 6),
        ("FONTNAME", (0, 1), (-1, -1), "Helvetica"),
        ("FONTSIZE", (0, 1), (-1, -1), 9),
        ("TOPPADDING", (0, 1), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 1), (-1, -1), 4),
        ("GRID", (0, 0), (-1, -1), 0.5, _BORDER_COLOR),
        ("ROWBACKGROUNDS", (0, 1), (-1, -2 if has_total_row else -1), [colors.white, _ALT_ROW_BG]),
    ]
    for col in align_right_cols:
        cmds.append(("ALIGN", (col, 0), (col, -1), "RIGHT"))
    if has_total_row:
        cmds.extend([
            ("BACKGROUND", (0, -1), (-1, -1), _ACCENT_BG),
            ("FONTNAME", (0, -1), (-1, -1), "Helvetica-Bold"),
        ])
    return TableStyle(cmds)


def generate_customer_bill_pdf(bill: dict) -> bytes:
    buf = BytesIO()
    doc = SimpleDocTemplate(
        buf,
        pagesize=A4,
        leftMargin=16 * mm,
        rightMargin=16 * mm,
        topMargin=16 * mm,
        bottomMargin=16 * mm,
        title=f"TiffinTrack Bill - {bill['customer_name']}",
    )
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle("BillTitle", parent=styles["Heading1"], fontSize=16, spaceAfter=4)
    sub_style = ParagraphStyle("BillSub", parent=styles["Normal"], fontSize=10, textColor=colors.HexColor("#4B5563"))
    section_style = ParagraphStyle("Section", parent=styles["Heading2"], fontSize=11, spaceBefore=10, spaceAfter=4)

    period = f"{month_name[bill['month']]} {bill['year']}"
    story = [
        Paragraph("TiffinTrack — Monthly Tiffin Bill", title_style),
        Paragraph(f"Billing Period: <b>{period}</b>", sub_style),
        Spacer(1, 8),
    ]

    info_rows = [
        ["Customer", bill["customer_name"], "Status", bill["status"]],
        ["Phone", bill.get("phone") or "-", "Address", bill.get("address") or "-"],
    ]
    info_tbl = Table(info_rows, colWidths=[24 * mm, 64 * mm, 24 * mm, 66 * mm])
    info_tbl.setStyle(TableStyle([
        ("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"),
        ("FONTNAME", (2, 0), (2, -1), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 9),
        ("BACKGROUND", (0, 0), (-1, -1), _ALT_ROW_BG),
        ("BOX", (0, 0), (-1, -1), 0.5, _BORDER_COLOR),
        ("INNERGRID", (0, 0), (-1, -1), 0.25, _BORDER_COLOR),
        ("TOPPADDING", (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
    ]))
    story.append(info_tbl)

    story.append(Paragraph("Meal & Rate Breakdown", section_style))
    rate_rows = [["Meal Type", "Quantity", "Rate", "Amount"]]
    for line in bill.get("morning_lines", []):
        rate_rows.append(["Morning", str(line["quantity"]), _fmt_rs(line["rate"]), _fmt_rs(line["amount"])])
    for line in bill.get("night_lines", []):
        rate_rows.append(["Night", str(line["quantity"]), _fmt_rs(line["rate"]), _fmt_rs(line["amount"])])
    if bill.get("extra_amount", 0) > 0:
        rate_rows.append(["Extras (Bhaji / Chapati / Add-ons)", "-", "-", _fmt_rs(bill["extra_amount"])])
    if len(rate_rows) == 1:
        rate_rows.append(["No tiffins delivered", "0", _fmt_rs(0), _fmt_rs(0)])
    rate_rows.append(["Total", str(bill["total_quantity"]), "-", _fmt_rs(bill["total_bill"])])

    rate_tbl = Table(rate_rows, colWidths=[56 * mm, 32 * mm, 45 * mm, 45 * mm])
    rate_tbl.setStyle(_base_table_style(align_right_cols=(1, 2, 3), has_total_row=True))
    story.append(rate_tbl)

    story.append(Paragraph("Bill Summary", section_style))
    summary_rows = [
        ["Description", "Amount"],
        ["Month Total Bill", _fmt_rs(bill["total_bill"])],
        ["Amount Paid (this month)", _fmt_rs(bill["amount_paid"])],
        ["Month Balance", _fmt_rs(bill["balance"])],
        ["Overall Outstanding (all months)", _fmt_rs(bill["overall_outstanding"])],
    ]
    summary_tbl = Table(summary_rows, colWidths=[120 * mm, 58 * mm])
    summary_tbl.setStyle(_base_table_style(align_right_cols=(1,), has_total_row=True))
    story.append(summary_tbl)

    daily = bill.get("daily", [])
    story.append(Paragraph("Daily Delivery Log", section_style))
    if daily:
        daily_rows = [["Date", "Morning", "Night", "Extra", "Day Amount"]]
        for d in daily:
            ex = d.get("extra_amount", 0)
            note = d.get("extra_note") or ""
            ex_text = f"{_fmt_rs(ex)}" + (f" ({note[:18]})" if note else "") if ex > 0 else (note[:22] or "-")
            daily_rows.append([
                d["date"],
                str(d["morning_quantity"]),
                str(d["night_quantity"]),
                ex_text,
                _fmt_rs(d["amount"]),
            ])
        daily_tbl = Table(daily_rows, colWidths=[30 * mm, 24 * mm, 24 * mm, 58 * mm, 42 * mm], repeatRows=1)
        daily_tbl.setStyle(_base_table_style(align_right_cols=(1, 2, 4)))
        story.append(daily_tbl)
    else:
        story.append(Paragraph("No deliveries recorded for this month.", styles["Normal"]))

    payments = bill.get("payments", [])
    if payments:
        story.append(Paragraph("Payments Recorded", section_style))
        pay_rows = [["Date", "Method", "Notes", "Amount"]]
        for p in payments:
            pay_rows.append([
                p["payment_date"],
                p["payment_method"],
                p.get("notes") or "-",
                _fmt_rs(p["amount"]),
            ])
        pay_tbl = Table(pay_rows, colWidths=[36 * mm, 30 * mm, 72 * mm, 40 * mm], repeatRows=1)
        pay_tbl.setStyle(_base_table_style(align_right_cols=(3,)))
        story.append(pay_tbl)

    doc.build(story)
    return buf.getvalue()


def generate_monthly_summary_pdf(summary: dict) -> bytes:
    buf = BytesIO()
    period = f"{month_name[summary['month']]} {summary['year']}"
    doc = SimpleDocTemplate(
        buf,
        pagesize=A4,
        leftMargin=12 * mm,
        rightMargin=12 * mm,
        topMargin=14 * mm,
        bottomMargin=14 * mm,
        title=f"TiffinTrack Monthly Summary - {period}",
    )
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle("SumTitle", parent=styles["Heading1"], fontSize=15, spaceAfter=4)
    sub_style = ParagraphStyle("SumSub", parent=styles["Normal"], fontSize=10, textColor=colors.HexColor("#4B5563"))

    story = [
        Paragraph(f"TiffinTrack — Monthly Billing Summary ({period})", title_style),
        Paragraph(f"Customers included: {len(summary['bills'])}", sub_style),
        Spacer(1, 8),
    ]

    rows = [["Customer", "M", "N", "Qty", "Bill", "Paid", "Balance", "All-Time Due"]]
    for b in summary["bills"]:
        rows.append([
            b["customer_name"][:24],
            str(b["morning_quantity"]),
            str(b["night_quantity"]),
            str(b["total_quantity"]),
            _fmt_rs(b["total_bill"]),
            _fmt_rs(b["amount_paid"]),
            _fmt_rs(b["balance"]),
            _fmt_rs(b["overall_outstanding"]),
        ])

    t = summary["totals"]
    rows.append([
        "Total",
        str(t["morning_quantity"]),
        str(t["night_quantity"]),
        str(t["total_quantity"]),
        _fmt_rs(t["revenue_generated"]),
        _fmt_rs(t["amount_collected"]),
        _fmt_rs(t["pending"]),
        "-",
    ])

    tbl = Table(
        rows,
        colWidths=[44 * mm, 13 * mm, 13 * mm, 14 * mm, 25 * mm, 25 * mm, 26 * mm, 26 * mm],
        repeatRows=1,
    )
    tbl.setStyle(_base_table_style(align_right_cols=(1, 2, 3, 4, 5, 6, 7), has_total_row=True))
    story.append(tbl)

    doc.build(story)
    return buf.getvalue()


def _style_excel_sheet(ws, headers: list[str], rows: list[list], total_row: list | None = None, currency_cols: tuple[int, ...] = ()):
    header_fill = PatternFill(start_color="1F2937", end_color="1F2937", fill_type="solid")
    header_font = Font(bold=True, color="FFFFFF")
    total_fill = PatternFill(start_color="EEF2FF", end_color="EEF2FF", fill_type="solid")
    total_font = Font(bold=True)
    thin = Side(border_style="thin", color="D1D5DB")
    border = Border(left=thin, right=thin, top=thin, bottom=thin)

    ws.append(headers)
    for col_idx in range(1, len(headers) + 1):
        cell = ws.cell(row=1, column=col_idx)
        cell.fill = header_fill
        cell.font = header_font
        cell.border = border
        cell.alignment = Alignment(horizontal="right" if col_idx in currency_cols else "left", vertical="center")

    for r_data in rows:
        ws.append(r_data)
        row_idx = ws.max_row
        for col_idx in range(1, len(headers) + 1):
            cell = ws.cell(row=row_idx, column=col_idx)
            cell.border = border
            if col_idx in currency_cols and isinstance(cell.value, (int, float)):
                cell.number_format = "#,##0.00"
                cell.alignment = Alignment(horizontal="right")

    if total_row is not None:
        ws.append(total_row)
        row_idx = ws.max_row
        for col_idx in range(1, len(headers) + 1):
            cell = ws.cell(row=row_idx, column=col_idx)
            cell.fill = total_fill
            cell.font = total_font
            cell.border = border
            if col_idx in currency_cols and isinstance(cell.value, (int, float)):
                cell.number_format = "#,##0.00"
                cell.alignment = Alignment(horizontal="right")

    ws.freeze_panes = "A2"
    for col_idx in range(1, len(headers) + 1):
        max_len = max(
            (len(str(ws.cell(row=r, column=col_idx).value or "")) for r in range(1, ws.max_row + 1)),
            default=10,
        )
        ws.column_dimensions[get_column_letter(col_idx)].width = min(max(max_len + 4, 12), 40)


def generate_monthly_excel(db: Session, year: int, month: int) -> bytes:
    wb = Workbook()

    # Sheet 1: Monthly Summary
    summary = all_bills(db, year, month)
    ws_summary = wb.active
    ws_summary.title = "Monthly Summary"
    sum_rows = [
        [
            b["customer_name"],
            b["status"],
            b["morning_quantity"],
            b["night_quantity"],
            b["total_quantity"],
            b["total_bill"],
            b["amount_paid"],
            b["balance"],
            b["overall_outstanding"],
            b.get("extra_amount", 0),
        ]
        for b in summary["bills"]
    ]
    t = summary["totals"]
    sum_total = [
        "Total",
        "",
        t["morning_quantity"],
        t["night_quantity"],
        t["total_quantity"],
        t["revenue_generated"],
        t["amount_collected"],
        t["pending"],
        "",
        t.get("extra_amount", 0),
    ]
    _style_excel_sheet(
        ws_summary,
        ["Customer", "Status", "Morning Qty", "Night Qty", "Total Qty", "Total Bill (Rs.)", "Paid (Rs.)", "Balance (Rs.)", "Overall Due (Rs.)", "Extra (Rs.)"],
        sum_rows,
        total_row=sum_total,
        currency_cols=(6, 7, 8, 9, 10),
    )

    # Sheet 2: Daily Register
    ws_daily = wb.create_sheet("Daily Register")
    start, end = month_bounds(year, month)
    records = (
        db.query(TiffinRecord)
        .options(joinedload(TiffinRecord.customer))
        .filter(TiffinRecord.delivery_date >= start, TiffinRecord.delivery_date < end)
        .order_by(TiffinRecord.delivery_date, TiffinRecord.customer_id)
        .all()
    )
    records.sort(key=lambda r: (r.delivery_date, r.customer.customer_name.lower()))
    daily_rows = []
    tot_m = tot_n = tot_extra_paise = tot_amt_paise = 0
    for r in records:
        ex_paise = r.extra_amount_paise or 0
        amt_paise = (
            r.morning_quantity * r.morning_price_snapshot_paise
            + r.night_quantity * r.night_price_snapshot_paise
            + ex_paise
        )
        tot_m += r.morning_quantity
        tot_n += r.night_quantity
        tot_extra_paise += ex_paise
        tot_amt_paise += amt_paise
        daily_rows.append([
            r.delivery_date.isoformat(),
            r.customer.customer_name,
            r.morning_quantity,
            rupees(r.morning_price_snapshot_paise),
            r.night_quantity,
            rupees(r.night_price_snapshot_paise),
            rupees(amt_paise),
            rupees(ex_paise),
            r.extra_note or "",
        ])
    _style_excel_sheet(
        ws_daily,
        ["Date", "Customer", "Morning Qty", "Morning Rate (Rs.)", "Night Qty", "Night Rate (Rs.)", "Day Amount (Rs.)", "Extra (Rs.)", "Extra Note"],
        daily_rows,
        total_row=["Total", "", tot_m, "", tot_n, "", rupees(tot_amt_paise), rupees(tot_extra_paise), ""],
        currency_cols=(4, 6, 7, 8),
    )

    # Sheet 3: Payments
    ws_pay = wb.create_sheet("Payments")
    payments = (
        db.query(Payment)
        .options(joinedload(Payment.customer))
        .filter(Payment.billing_month == month_key(year, month))
        .order_by(Payment.payment_date, Payment.id)
        .all()
    )
    pay_rows = [
        [
            p.payment_date.isoformat(),
            p.customer.customer_name,
            rupees(p.amount_paise),
            p.payment_method,
            p.notes or "",
        ]
        for p in payments
    ]
    _style_excel_sheet(
        ws_pay,
        ["Payment Date", "Customer", "Amount (Rs.)", "Method", "Notes"],
        pay_rows,
        total_row=["Total", "", rupees(sum(p.amount_paise for p in payments)), "", ""],
        currency_cols=(3,),
    )

    buf = BytesIO()
    wb.save(buf)
    return buf.getvalue()
