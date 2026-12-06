"""Single source of truth for all bill / revenue maths.
Nothing here is stored: bills are always recomputed from daily records,
so editing a past day automatically corrects every bill and report."""
from calendar import month_abbr
from collections import defaultdict
from datetime import date
from sqlalchemy import func
from sqlalchemy.orm import Session
from ..models import Customer, Payment, TiffinRecord
from ..schemas import rupees


def month_key(year: int, month: int) -> str:
    return f"{year:04d}-{month:02d}"


def month_bounds(year: int, month: int):
    start = date(year, month, 1)
    end = date(year + 1, 1, 1) if month == 12 else date(year, month + 1, 1)
    return start, end


def _lines(bucket: dict) -> list:
    return [{"quantity": q, "rate": rupees(rate), "amount": rupees(q * rate)}
            for rate, q in sorted(bucket.items())]


def customer_bill(db: Session, customer: Customer, year: int, month: int, with_daily=True) -> dict:
    start, end = month_bounds(year, month)
    records = (db.query(TiffinRecord)
               .filter(TiffinRecord.customer_id == customer.id,
                       TiffinRecord.delivery_date >= start, TiffinRecord.delivery_date < end)
               .order_by(TiffinRecord.delivery_date).all())

    morning, night, daily = defaultdict(int), defaultdict(int), []
    m_paise = n_paise = extra_paise = m_qty = n_qty = 0
    for r in records:
        if r.morning_quantity:
            morning[r.morning_price_snapshot_paise] += r.morning_quantity
        if r.night_quantity:
            night[r.night_price_snapshot_paise] += r.night_quantity
        m_amt = r.morning_quantity * r.morning_price_snapshot_paise
        n_amt = r.night_quantity * r.night_price_snapshot_paise
        ex_amt = r.extra_amount_paise or 0
        m_paise += m_amt; n_paise += n_amt; extra_paise += ex_amt
        m_qty += r.morning_quantity; n_qty += r.night_quantity
        daily.append({
            "date": r.delivery_date.isoformat(),
            "morning_quantity": r.morning_quantity,
            "night_quantity": r.night_quantity,
            "extra_amount": rupees(ex_amt),
            "extra_note": r.extra_note,
            "amount": rupees(m_amt + n_amt + ex_amt),
        })

    month_payments = (db.query(Payment)
                      .filter(Payment.customer_id == customer.id,
                              Payment.billing_month == month_key(year, month))
                      .order_by(Payment.payment_date, Payment.id).all())
    paid = sum(p.amount_paise for p in month_payments)
    total = m_paise + n_paise + extra_paise

    billed_all = (db.query(func.coalesce(func.sum(
        TiffinRecord.morning_quantity * TiffinRecord.morning_price_snapshot_paise +
        TiffinRecord.night_quantity * TiffinRecord.night_price_snapshot_paise +
        TiffinRecord.extra_amount_paise), 0))
        .filter(TiffinRecord.customer_id == customer.id).scalar())
    paid_all = (db.query(func.coalesce(func.sum(Payment.amount_paise), 0))
                .filter(Payment.customer_id == customer.id).scalar())

    out = {
        "customer_id": customer.id, "customer_name": customer.customer_name,
        "status": customer.status, "year": year, "month": month,
        "morning_quantity": m_qty, "night_quantity": n_qty, "total_quantity": m_qty + n_qty,
        "morning_amount": rupees(m_paise), "night_amount": rupees(n_paise),
        "extra_amount": rupees(extra_paise),
        "morning_lines": _lines(morning), "night_lines": _lines(night),
        "total_bill": rupees(total), "amount_paid": rupees(paid),
        "balance": rupees(total - paid),
        "overall_outstanding": rupees(billed_all - paid_all),  # across all months
    }
    if with_daily:
        out["phone"] = customer.phone
        out["address"] = customer.address
        out["daily"] = daily
        out["payments"] = [
            {
                "id": p.id,
                "amount": rupees(p.amount_paise),
                "payment_date": p.payment_date.isoformat(),
                "payment_method": p.payment_method,
                "notes": p.notes,
            }
            for p in month_payments
        ]
    return out


def all_bills(db: Session, year: int, month: int) -> dict:
    """Bills for every customer who is active or has activity in the month."""
    start, end = month_bounds(year, month)
    ids = {i for (i,) in db.query(TiffinRecord.customer_id).filter(
        TiffinRecord.delivery_date >= start, TiffinRecord.delivery_date < end)}
    ids |= {i for (i,) in db.query(Payment.customer_id).filter(
        Payment.billing_month == month_key(year, month))}
    q = db.query(Customer)
    customers = [c for c in q.order_by(Customer.customer_name).all()
                 if c.id in ids or c.status == "Active"]
    bills = [customer_bill(db, c, year, month, with_daily=False) for c in customers]
    return {
        "year": year, "month": month, "bills": bills,
        "totals": {
            "morning_quantity": sum(b["morning_quantity"] for b in bills),
            "night_quantity": sum(b["night_quantity"] for b in bills),
            "total_quantity": sum(b["total_quantity"] for b in bills),
            "extra_amount": round(sum(b["extra_amount"] for b in bills), 2),
            "revenue_generated": round(sum(b["total_bill"] for b in bills), 2),
            "amount_collected": round(sum(b["amount_paid"] for b in bills), 2),
            "pending": round(sum(b["balance"] for b in bills), 2),
        },
    }


def customer_history(db: Session, customer: Customer) -> list:
    """Month-by-month billed / paid / balance for one customer."""
    billed, paid = defaultdict(int), defaultdict(int)
    qty = defaultdict(int)
    for r in db.query(TiffinRecord).filter(TiffinRecord.customer_id == customer.id):
        k = month_key(r.delivery_date.year, r.delivery_date.month)
        billed[k] += (
            r.morning_quantity * r.morning_price_snapshot_paise
            + r.night_quantity * r.night_price_snapshot_paise
            + (r.extra_amount_paise or 0)
        )
        qty[k] += r.morning_quantity + r.night_quantity
    for p in db.query(Payment).filter(Payment.customer_id == customer.id):
        paid[p.billing_month] += p.amount_paise
    return [{"month": k, "tiffins": qty[k], "billed": rupees(billed[k]),
             "paid": rupees(paid[k]), "balance": rupees(billed[k] - paid[k])}
            for k in sorted(set(billed) | set(paid), reverse=True)]


def dashboard_summary(db: Session, target_date: date) -> dict:
    """Today's delivery snapshot, current month summary, and overall outstanding."""
    active_count = db.query(func.count(Customer.id)).filter(Customer.status == "Active").scalar()
    inactive_count = db.query(func.count(Customer.id)).filter(Customer.status == "Inactive").scalar()

    day_records = db.query(TiffinRecord).filter(TiffinRecord.delivery_date == target_date).all()
    day_m_qty = sum(r.morning_quantity for r in day_records)
    day_n_qty = sum(r.night_quantity for r in day_records)
    day_rev_paise = sum(
        r.morning_quantity * r.morning_price_snapshot_paise
        + r.night_quantity * r.night_price_snapshot_paise
        + (r.extra_amount_paise or 0)
        for r in day_records
    )

    m_key = month_key(target_date.year, target_date.month)
    start, end = month_bounds(target_date.year, target_date.month)
    month_records = db.query(TiffinRecord).filter(
        TiffinRecord.delivery_date >= start, TiffinRecord.delivery_date < end
    ).all()
    m_qty = sum(r.morning_quantity for r in month_records)
    n_qty = sum(r.night_quantity for r in month_records)
    m_rev_paise = sum(
        r.morning_quantity * r.morning_price_snapshot_paise
        + r.night_quantity * r.night_price_snapshot_paise
        + (r.extra_amount_paise or 0)
        for r in month_records
    )

    month_payments = db.query(Payment).filter(Payment.billing_month == m_key).all()
    by_method = {"Cash": 0, "UPI": 0, "Other": 0}
    m_paid_paise = 0
    for p in month_payments:
        m_paid_paise += p.amount_paise
        by_method[p.payment_method] = by_method.get(p.payment_method, 0) + p.amount_paise

    billed_all = db.query(func.coalesce(func.sum(
        TiffinRecord.morning_quantity * TiffinRecord.morning_price_snapshot_paise
        + TiffinRecord.night_quantity * TiffinRecord.night_price_snapshot_paise
        + TiffinRecord.extra_amount_paise
    ), 0)).scalar()
    paid_all = db.query(func.coalesce(func.sum(Payment.amount_paise), 0)).scalar()

    return {
        "date": target_date.isoformat(),
        "customers": {
            "active": active_count,
            "inactive": inactive_count,
            "total": active_count + inactive_count,
        },
        "today": {
            "morning_quantity": day_m_qty,
            "night_quantity": day_n_qty,
            "total_quantity": day_m_qty + day_n_qty,
            "customers_served": len(day_records),
            "revenue": rupees(day_rev_paise),
        },
        "month": {
            "year": target_date.year,
            "month": target_date.month,
            "morning_quantity": m_qty,
            "night_quantity": n_qty,
            "total_quantity": m_qty + n_qty,
            "revenue_generated": rupees(m_rev_paise),
            "amount_collected": rupees(m_paid_paise),
            "pending": rupees(m_rev_paise - m_paid_paise),
            "payment_methods": {k: rupees(v) for k, v in by_method.items()},
        },
        "overall_outstanding": rupees(billed_all - paid_all),
    }


def yearly_summary(db: Session, year: int) -> dict:
    """Month-by-month revenue, collection, and tiffin volume for a full calendar year."""
    start, end = date(year, 1, 1), date(year + 1, 1, 1)
    m_qty = defaultdict(int)
    n_qty = defaultdict(int)
    rev_paise = defaultdict(int)
    paid_paise = defaultdict(int)

    for r in db.query(TiffinRecord).filter(TiffinRecord.delivery_date >= start, TiffinRecord.delivery_date < end):
        mo = r.delivery_date.month
        m_qty[mo] += r.morning_quantity
        n_qty[mo] += r.night_quantity
        rev_paise[mo] += (
            r.morning_quantity * r.morning_price_snapshot_paise
            + r.night_quantity * r.night_price_snapshot_paise
            + (r.extra_amount_paise or 0)
        )

    for p in db.query(Payment).filter(Payment.billing_month.like(f"{year:04d}-%")):
        mo = int(p.billing_month.split("-")[1])
        paid_paise[mo] += p.amount_paise

    months = []
    for mo in range(1, 13):
        rev = rev_paise[mo]
        paid = paid_paise[mo]
        months.append({
            "month": mo,
            "month_name": month_abbr[mo],
            "billing_month": month_key(year, mo),
            "morning_quantity": m_qty[mo],
            "night_quantity": n_qty[mo],
            "total_quantity": m_qty[mo] + n_qty[mo],
            "revenue_generated": rupees(rev),
            "amount_collected": rupees(paid),
            "pending": rupees(rev - paid),
        })

    tot_rev = sum(rev_paise.values())
    tot_paid = sum(paid_paise.values())
    return {
        "year": year,
        "months": months,
        "totals": {
            "morning_quantity": sum(m_qty.values()),
            "night_quantity": sum(n_qty.values()),
            "total_quantity": sum(m_qty.values()) + sum(n_qty.values()),
            "revenue_generated": rupees(tot_rev),
            "amount_collected": rupees(tot_paid),
            "pending": rupees(tot_rev - tot_paid),
        },
    }


def outstanding_balances(db: Session, only_due: bool = False) -> dict:
    """All-time billed, paid, and net outstanding balance per customer."""
    billed_rows = (
        db.query(
            TiffinRecord.customer_id,
            func.coalesce(func.sum(
                TiffinRecord.morning_quantity * TiffinRecord.morning_price_snapshot_paise
                + TiffinRecord.night_quantity * TiffinRecord.night_price_snapshot_paise
                + TiffinRecord.extra_amount_paise
            ), 0),
        )
        .group_by(TiffinRecord.customer_id)
        .all()
    )
    paid_rows = (
        db.query(Payment.customer_id, func.coalesce(func.sum(Payment.amount_paise), 0))
        .group_by(Payment.customer_id)
        .all()
    )
    billed_map = {cid: amt for cid, amt in billed_rows}
    paid_map = {cid: amt for cid, amt in paid_rows}

    items = []
    total_due_paise = 0
    for c in db.query(Customer).order_by(Customer.customer_name).all():
        b = billed_map.get(c.id, 0)
        p = paid_map.get(c.id, 0)
        due = b - p
        if only_due and due <= 0:
            continue
        total_due_paise += due
        items.append({
            "customer_id": c.id,
            "customer_name": c.customer_name,
            "phone": c.phone,
            "status": c.status,
            "total_billed": rupees(b),
            "total_paid": rupees(p),
            "outstanding": rupees(due),
        })

    items.sort(key=lambda x: (-x["outstanding"], x["customer_name"].lower()))
    return {"customers": items, "total_outstanding": rupees(total_due_paise)}
