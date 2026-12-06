import re
from fastapi import APIRouter, Depends, HTTPException, Query, Response
from sqlalchemy.orm import Session
from ..auth import current_user
from ..database import get_db
from ..models import Customer
from ..services.billing import all_bills, customer_bill, month_key
from ..services.exports import (
    generate_customer_bill_pdf,
    generate_monthly_excel,
    generate_monthly_summary_pdf,
)

router = APIRouter(prefix="/billing", tags=["billing"], dependencies=[Depends(current_user)])


def _safe_slug(name: str) -> str:
    slug = re.sub(r"[^A-Za-z0-9_-]+", "_", name.strip()).strip("_")
    return slug or "customer"


@router.get("")
def monthly_bills(year: int, month: int = Query(ge=1, le=12), db: Session = Depends(get_db)):
    return all_bills(db, year, month)


@router.get("/export/pdf")
def export_monthly_pdf(year: int, month: int = Query(ge=1, le=12), db: Session = Depends(get_db)):
    data = generate_monthly_summary_pdf(all_bills(db, year, month))
    filename = f"tiffintrack-summary-{month_key(year, month)}.pdf"
    return Response(
        content=data,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@router.get("/export/excel")
def export_monthly_excel(year: int, month: int = Query(ge=1, le=12), db: Session = Depends(get_db)):
    data = generate_monthly_excel(db, year, month)
    filename = f"tiffintrack-report-{month_key(year, month)}.xlsx"
    return Response(
        content=data,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@router.get("/{customer_id}")
def one_bill(customer_id: int, year: int, month: int = Query(ge=1, le=12), db: Session = Depends(get_db)):
    c = db.get(Customer, customer_id)
    if not c:
        raise HTTPException(404, "Customer not found")
    return customer_bill(db, c, year, month)


@router.get("/{customer_id}/pdf")
def one_bill_pdf(customer_id: int, year: int, month: int = Query(ge=1, le=12), db: Session = Depends(get_db)):
    c = db.get(Customer, customer_id)
    if not c:
        raise HTTPException(404, "Customer not found")
    bill = customer_bill(db, c, year, month)
    data = generate_customer_bill_pdf(bill)
    filename = f"bill-{_safe_slug(c.customer_name)}-{month_key(year, month)}.pdf"
    return Response(
        content=data,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )
