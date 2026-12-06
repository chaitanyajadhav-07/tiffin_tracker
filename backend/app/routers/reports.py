from datetime import date as date_type
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query, Response
from sqlalchemy.orm import Session
from ..auth import current_user
from ..database import get_db
from ..models import Customer
from ..services.billing import (
    all_bills,
    customer_bill,
    dashboard_summary,
    month_key,
    outstanding_balances,
    yearly_summary,
)
from ..services.exports import (
    generate_customer_bill_pdf,
    generate_monthly_excel,
    generate_monthly_summary_pdf,
)
from .billing import _safe_slug

router = APIRouter(prefix="/reports", tags=["reports"], dependencies=[Depends(current_user)])


@router.get("/dashboard")
def get_dashboard(date: Optional[date_type] = None, db: Session = Depends(get_db)):
    return dashboard_summary(db, date or date_type.today())


@router.get("/yearly")
def get_yearly(year: int = Query(ge=2000, le=2100), db: Session = Depends(get_db)):
    return yearly_summary(db, year)


@router.get("/outstanding")
def get_outstanding(only_due: bool = False, db: Session = Depends(get_db)):
    return outstanding_balances(db, only_due=only_due)


@router.get("/monthly/pdf")
def download_monthly_pdf(year: int, month: int = Query(ge=1, le=12), db: Session = Depends(get_db)):
    data = generate_monthly_summary_pdf(all_bills(db, year, month))
    filename = f"tiffintrack-summary-{month_key(year, month)}.pdf"
    return Response(
        content=data,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@router.get("/monthly/excel")
def download_monthly_excel(year: int, month: int = Query(ge=1, le=12), db: Session = Depends(get_db)):
    data = generate_monthly_excel(db, year, month)
    filename = f"tiffintrack-report-{month_key(year, month)}.xlsx"
    return Response(
        content=data,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@router.get("/customer/{customer_id}/pdf")
def download_customer_pdf(customer_id: int, year: int, month: int = Query(ge=1, le=12), db: Session = Depends(get_db)):
    c = db.get(Customer, customer_id)
    if not c:
        raise HTTPException(404, "Customer not found")
    data = generate_customer_bill_pdf(customer_bill(db, c, year, month))
    filename = f"bill-{_safe_slug(c.customer_name)}-{month_key(year, month)}.pdf"
    return Response(
        content=data,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )
