from datetime import date
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from ..auth import current_user
from ..database import get_db
from ..models import Customer, Payment, TiffinRecord
from ..schemas import CustomerIn, StatusIn, customer_out, to_paise
from ..services.billing import customer_history

router = APIRouter(prefix="/customers", tags=["customers"], dependencies=[Depends(current_user)])


def _get(db, customer_id) -> Customer:
    c = db.get(Customer, customer_id)
    if not c:
        raise HTTPException(404, "Customer not found")
    return c


@router.get("")
def list_customers(search: Optional[str] = None, status: Optional[str] = None,
                   db: Session = Depends(get_db)):
    q = db.query(Customer)
    if search:
        q = q.filter(Customer.customer_name.ilike(f"%{search.strip()}%"))
    if status in ("Active", "Inactive"):
        q = q.filter(Customer.status == status)
    return [customer_out(c) for c in q.order_by(Customer.customer_name)]


@router.post("", status_code=201)
def create_customer(body: CustomerIn, db: Session = Depends(get_db)):
    c = Customer(customer_name=body.customer_name, phone=body.phone, address=body.address,
                 morning_price_paise=to_paise(body.morning_price),
                 night_price_paise=to_paise(body.night_price),
                 joining_date=body.joining_date or date.today(), status=body.status)
    db.add(c); db.commit(); db.refresh(c)
    return customer_out(c)


@router.get("/{customer_id}")
def get_customer(customer_id: int, db: Session = Depends(get_db)):
    return customer_out(_get(db, customer_id))


@router.put("/{customer_id}")
def update_customer(customer_id: int, body: CustomerIn, db: Session = Depends(get_db)):
    """Changing prices here only affects FUTURE entries; saved records keep their snapshot."""
    c = _get(db, customer_id)
    c.customer_name, c.phone, c.address = body.customer_name, body.phone, body.address
    c.morning_price_paise = to_paise(body.morning_price)
    c.night_price_paise = to_paise(body.night_price)
    if body.joining_date:
        c.joining_date = body.joining_date
    c.status = body.status
    db.commit(); db.refresh(c)
    return customer_out(c)


@router.patch("/{customer_id}/status")
def set_status(customer_id: int, body: StatusIn, db: Session = Depends(get_db)):
    c = _get(db, customer_id)
    c.status = body.status
    db.commit()
    return customer_out(c)


@router.get("/{customer_id}/history")
def history(customer_id: int, db: Session = Depends(get_db)):
    c = _get(db, customer_id)
    return {"customer": customer_out(c), "months": customer_history(db, c)}


@router.delete("/{customer_id}")
def delete_customer(customer_id: int, db: Session = Depends(get_db)):
    """Only customers with no tiffin records or payments can be deleted; others should be marked Inactive."""
    c = _get(db, customer_id)
    has_records = db.query(TiffinRecord.id).filter(TiffinRecord.customer_id == customer_id).first()
    has_payments = db.query(Payment.id).filter(Payment.customer_id == customer_id).first()
    if has_records or has_payments:
        raise HTTPException(409, "Customer has existing tiffin records or payments; mark Inactive instead")
    db.delete(c)
    db.commit()
    return {"ok": True, "id": customer_id}
