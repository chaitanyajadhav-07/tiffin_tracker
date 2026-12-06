from datetime import date
from typing import Literal, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, Response
from fastapi.responses import JSONResponse
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, joinedload
from ..auth import current_user
from ..database import get_db
from ..models import Customer, Payment
from ..schemas import PaymentIn, PaymentUpdateIn, payment_out, rupees, to_paise
from ..services.billing import month_key

router = APIRouter(prefix="/payments", tags=["payments"], dependencies=[Depends(current_user)])


def _get_payment(db: Session, payment_id: int) -> Payment:
    p = (db.query(Payment)
         .options(joinedload(Payment.customer))
         .filter(Payment.id == payment_id)
         .first())
    if not p:
        raise HTTPException(404, "Payment not found")
    return p


@router.get("")
def list_payments(
    customer_id: Optional[int] = None,
    year: Optional[int] = None,
    month: Optional[int] = Query(default=None, ge=1, le=12),
    billing_month: Optional[str] = Query(default=None, pattern=r"^\d{4}-(0[1-9]|1[0-2])$"),
    payment_method: Optional[Literal["Cash", "UPI", "Other"]] = None,
    db: Session = Depends(get_db),
):
    if month is not None and year is None:
        raise HTTPException(422, "year is required when month is provided")

    q = db.query(Payment).options(joinedload(Payment.customer))
    if customer_id is not None:
        q = q.filter(Payment.customer_id == customer_id)
    if billing_month:
        q = q.filter(Payment.billing_month == billing_month)
    elif year is not None and month is not None:
        q = q.filter(Payment.billing_month == month_key(year, month))
    elif year is not None:
        q = q.filter(Payment.billing_month.like(f"{year:04d}-%"))
    if payment_method:
        q = q.filter(Payment.payment_method == payment_method)

    items = q.order_by(Payment.payment_date.desc(), Payment.id.desc()).all()
    return {
        "payments": [payment_out(p) for p in items],
        "total_amount": rupees(sum(p.amount_paise for p in items)),
        "count": len(items),
    }


@router.post("", status_code=201)
def create_payment(body: PaymentIn, response: Response, db: Session = Depends(get_db)):
    if body.idempotency_key:
        existing = (db.query(Payment)
                    .options(joinedload(Payment.customer))
                    .filter(Payment.idempotency_key == body.idempotency_key)
                    .first())
        if existing:
            return JSONResponse(status_code=200, content=payment_out(existing))

    customer = db.get(Customer, body.customer_id)
    if not customer:
        raise HTTPException(404, "Customer not found")

    p = Payment(
        customer_id=customer.id,
        amount_paise=to_paise(body.amount),
        payment_date=body.payment_date or date.today(),
        payment_method=body.payment_method,
        notes=body.notes,
        billing_month=body.billing_month,
        idempotency_key=body.idempotency_key,
    )
    db.add(p)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        if body.idempotency_key:
            existing = (db.query(Payment)
                        .options(joinedload(Payment.customer))
                        .filter(Payment.idempotency_key == body.idempotency_key)
                        .first())
            if existing:
                return JSONResponse(status_code=200, content=payment_out(existing))
        raise HTTPException(409, "Duplicate payment")
    db.refresh(p)
    return payment_out(p)


@router.get("/{payment_id}")
def get_payment(payment_id: int, db: Session = Depends(get_db)):
    return payment_out(_get_payment(db, payment_id))


@router.put("/{payment_id}")
def update_payment(payment_id: int, body: PaymentUpdateIn, db: Session = Depends(get_db)):
    p = _get_payment(db, payment_id)
    if body.amount is not None:
        p.amount_paise = to_paise(body.amount)
    if body.payment_date is not None:
        p.payment_date = body.payment_date
    if body.payment_method is not None:
        p.payment_method = body.payment_method
    if "notes" in body.model_fields_set:
        p.notes = body.notes
    if body.billing_month is not None:
        p.billing_month = body.billing_month
    db.commit()
    db.refresh(p)
    return payment_out(p)


@router.delete("/{payment_id}")
def delete_payment(payment_id: int, db: Session = Depends(get_db)):
    p = _get_payment(db, payment_id)
    db.delete(p)
    db.commit()
    return {"ok": True, "id": payment_id}
