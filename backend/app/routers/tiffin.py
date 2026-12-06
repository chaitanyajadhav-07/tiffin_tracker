from collections import defaultdict
from datetime import date, datetime, timezone
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from ..auth import current_user
from ..database import get_db
from ..models import Customer, TiffinRecord
from ..schemas import DayIn, rupees, to_paise
from ..services.billing import month_bounds

router = APIRouter(prefix="/tiffin", tags=["tiffin"], dependencies=[Depends(current_user)])


def _row(c: Customer, r: TiffinRecord | None) -> dict:
    mp = r.morning_price_snapshot_paise if r else c.morning_price_paise
    np_ = r.night_price_snapshot_paise if r else c.night_price_paise
    mq = r.morning_quantity if r else 0
    nq = r.night_quantity if r else 0
    extra_paise = r.extra_amount_paise if r else 0
    extra_note = r.extra_note if r else None
    return {
        "customer_id": c.id,
        "customer_name": c.customer_name,
        "status": c.status,
        "morning_quantity": mq,
        "night_quantity": nq,
        "morning_price": rupees(mp),
        "night_price": rupees(np_),
        "morning_amount": rupees(mq * mp),
        "night_amount": rupees(nq * np_),
        "extra_amount": rupees(extra_paise),
        "extra_note": extra_note,
        "daily_amount": rupees(mq * mp + nq * np_ + extra_paise),
    }


@router.get("")
def get_day(date: date = Query(...), db: Session = Depends(get_db)):
    """Active customers plus any inactive customer who already has a record that day."""
    records = {r.customer_id: r for r in db.query(TiffinRecord).filter(TiffinRecord.delivery_date == date)}
    customers = [c for c in db.query(Customer).order_by(Customer.customer_name)
                 if c.status == "Active" or c.id in records]
    rows = [_row(c, records.get(c.id)) for c in customers]
    return {
        "date": date.isoformat(),
        "rows": rows,
        "totals": {
            "morning": sum(r["morning_quantity"] for r in rows),
            "night": sum(r["night_quantity"] for r in rows),
            "extra_amount": round(sum(r["extra_amount"] for r in rows), 2),
            "amount": round(sum(r["daily_amount"] for r in rows), 2),
        },
    }


@router.put("")
def save_day(body: DayIn, date: date = Query(...), db: Session = Depends(get_db)):
    ids = [e.customer_id for e in body.entries]
    if len(ids) != len(set(ids)):
        raise HTTPException(422, "A customer appears twice in this entry")
    existing = {r.customer_id: r for r in db.query(TiffinRecord).filter(TiffinRecord.delivery_date == date)}
    customers = {c.id: c for c in db.query(Customer).filter(Customer.id.in_(ids))} if ids else {}
    for e in body.entries:
        c = customers.get(e.customer_id)
        if not c:
            raise HTTPException(404, f"Customer {e.customer_id} not found")
        rec = existing.get(c.id)
        extra_paise = to_paise(e.extra_amount)
        extra_note = e.extra_note if extra_paise > 0 or e.extra_note else None
        all_zero = e.morning_quantity == 0 and e.night_quantity == 0 and extra_paise == 0
        if rec:
            if all_zero:
                db.delete(rec)  # nothing delivered: keep the table clean
            else:  # edit quantities & extras only, the original price snapshot is kept
                rec.morning_quantity, rec.night_quantity = e.morning_quantity, e.night_quantity
                rec.extra_amount_paise = extra_paise
                rec.extra_note = extra_note
                rec.updated_at = datetime.now(timezone.utc)
        elif not all_zero:
            if c.status != "Active":
                raise HTTPException(400, f"{c.customer_name} is inactive")
            db.add(TiffinRecord(
                customer_id=c.id,
                delivery_date=date,
                morning_quantity=e.morning_quantity,
                night_quantity=e.night_quantity,
                morning_price_snapshot_paise=c.morning_price_paise,
                night_price_snapshot_paise=c.night_price_paise,
                extra_amount_paise=extra_paise,
                extra_note=extra_note,
            ))
    db.commit()
    return get_day(date, db)


@router.get("/calendar")
def calendar(year: int, month: int = Query(ge=1, le=12), db: Session = Depends(get_db)):
    start, end = month_bounds(year, month)
    days = defaultdict(lambda: {"morning": 0, "night": 0, "customers": 0})
    for r in db.query(TiffinRecord).filter(TiffinRecord.delivery_date >= start,
                                           TiffinRecord.delivery_date < end):
        d = days[r.delivery_date.isoformat()]
        d["morning"] += r.morning_quantity; d["night"] += r.night_quantity; d["customers"] += 1
    return {"year": year, "month": month, "days": days}
