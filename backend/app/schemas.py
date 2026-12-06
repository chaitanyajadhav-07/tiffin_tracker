from datetime import date
from decimal import Decimal
from typing import Literal, Optional
from pydantic import BaseModel, Field, field_validator


def to_paise(value: Decimal) -> int:
    return int((Decimal(value) * 100).quantize(Decimal("1")))


def rupees(paise: int) -> float:
    return round(paise / 100, 2)


class LoginIn(BaseModel):
    email: str
    password: str


class PasswordChangeIn(BaseModel):
    old_password: str
    new_password: str = Field(min_length=6)


class CustomerIn(BaseModel):
    customer_name: str = Field(min_length=1, max_length=100)
    phone: Optional[str] = Field(default=None, max_length=20)
    address: Optional[str] = Field(default=None, max_length=300)
    morning_price: Decimal = Field(ge=0, le=100000, decimal_places=2)
    night_price: Decimal = Field(ge=0, le=100000, decimal_places=2)
    joining_date: Optional[date] = None
    status: Literal["Active", "Inactive"] = "Active"

    @field_validator("customer_name")
    @classmethod
    def _strip(cls, v):
        v = v.strip()
        if not v:
            raise ValueError("Name cannot be empty")
        return v

    @field_validator("phone", "address")
    @classmethod
    def _clean_optional(cls, v):
        if v is None:
            return None
        v = v.strip()
        return v or None


class StatusIn(BaseModel):
    status: Literal["Active", "Inactive"]


class EntryIn(BaseModel):
    customer_id: int
    morning_quantity: int = Field(ge=0, le=100)
    night_quantity: int = Field(ge=0, le=100)
    extra_amount: Decimal = Field(default=Decimal("0"), ge=0, le=100000, decimal_places=2)
    extra_note: Optional[str] = Field(default=None, max_length=200)

    @field_validator("extra_note")
    @classmethod
    def _clean_extra_note(cls, v):
        if v is None:
            return None
        v = v.strip()
        return v or None


class DayIn(BaseModel):
    entries: list[EntryIn]


class PaymentIn(BaseModel):
    customer_id: int
    amount: Decimal = Field(gt=0, le=1000000, decimal_places=2)
    payment_date: Optional[date] = None
    payment_method: Literal["Cash", "UPI", "Other"] = "Cash"
    notes: Optional[str] = Field(default=None, max_length=300)
    billing_month: str = Field(pattern=r"^\d{4}-(0[1-9]|1[0-2])$")
    idempotency_key: Optional[str] = Field(default=None, max_length=128)

    @field_validator("notes", "idempotency_key")
    @classmethod
    def _clean_optional(cls, v):
        if v is None:
            return None
        v = v.strip()
        return v or None


class PaymentUpdateIn(BaseModel):
    amount: Optional[Decimal] = Field(default=None, gt=0, le=1000000, decimal_places=2)
    payment_date: Optional[date] = None
    payment_method: Optional[Literal["Cash", "UPI", "Other"]] = None
    notes: Optional[str] = Field(default=None, max_length=300)
    billing_month: Optional[str] = Field(default=None, pattern=r"^\d{4}-(0[1-9]|1[0-2])$")

    @field_validator("notes")
    @classmethod
    def _clean_notes(cls, v):
        if v is None:
            return None
        v = v.strip()
        return v or None


def customer_out(c) -> dict:
    return {
        "id": c.id, "customer_name": c.customer_name, "phone": c.phone, "address": c.address,
        "morning_price": rupees(c.morning_price_paise), "night_price": rupees(c.night_price_paise),
        "joining_date": c.joining_date.isoformat(), "status": c.status,
    }


def payment_out(p) -> dict:
    return {
        "id": p.id,
        "customer_id": p.customer_id,
        "customer_name": p.customer.customer_name if p.customer else None,
        "amount": rupees(p.amount_paise),
        "payment_date": p.payment_date.isoformat(),
        "payment_method": p.payment_method,
        "notes": p.notes,
        "billing_month": p.billing_month,
        "created_at": p.created_at.isoformat() if p.created_at else None,
    }
