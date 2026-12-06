from datetime import date, datetime, timezone
from sqlalchemy import (Column, Integer, String, Date, DateTime, ForeignKey,
                        UniqueConstraint, CheckConstraint)
from sqlalchemy.orm import relationship
from .database import Base


def _now():
    return datetime.now(timezone.utc)


class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True)
    name = Column(String, nullable=False)
    email = Column(String, unique=True, nullable=False)
    hashed_password = Column(String, nullable=False)


class Customer(Base):
    """Prices are stored in paise (1 rupee = 100 paise) to avoid float errors."""
    __tablename__ = "customers"
    id = Column(Integer, primary_key=True)
    customer_name = Column(String, nullable=False, index=True)
    phone = Column(String)
    address = Column(String)
    morning_price_paise = Column(Integer, nullable=False, default=0)
    night_price_paise = Column(Integer, nullable=False, default=0)
    joining_date = Column(Date, nullable=False, default=date.today)
    status = Column(String, nullable=False, default="Active")  # Active / Inactive

    records = relationship("TiffinRecord", back_populates="customer")
    payments = relationship("Payment", back_populates="customer")


class TiffinRecord(Base):
    __tablename__ = "tiffin_records"
    __table_args__ = (
        UniqueConstraint("customer_id", "delivery_date", name="uq_customer_date"),
        CheckConstraint(
            "morning_quantity >= 0 AND night_quantity >= 0 AND extra_amount_paise >= 0",
            name="ck_qty_nonneg",
        ),
    )
    id = Column(Integer, primary_key=True)
    customer_id = Column(Integer, ForeignKey("customers.id", ondelete="RESTRICT"), nullable=False, index=True)
    delivery_date = Column(Date, nullable=False, index=True)
    morning_quantity = Column(Integer, nullable=False, default=0)
    night_quantity = Column(Integer, nullable=False, default=0)
    morning_price_snapshot_paise = Column(Integer, nullable=False)
    night_price_snapshot_paise = Column(Integer, nullable=False)
    extra_amount_paise = Column(Integer, nullable=False, default=0)
    extra_note = Column(String)
    created_at = Column(DateTime(timezone=True), default=_now)
    updated_at = Column(DateTime(timezone=True), default=_now, onupdate=_now)

    customer = relationship("Customer", back_populates="records")


class Payment(Base):
    __tablename__ = "payments"
    __table_args__ = (CheckConstraint("amount_paise > 0", name="ck_amount_positive"),)
    id = Column(Integer, primary_key=True)
    customer_id = Column(Integer, ForeignKey("customers.id", ondelete="RESTRICT"), nullable=False, index=True)
    amount_paise = Column(Integer, nullable=False)
    payment_date = Column(Date, nullable=False)
    payment_method = Column(String, nullable=False, default="Cash")  # Cash / UPI / Other
    notes = Column(String)
    billing_month = Column(String, nullable=False, index=True)  # "YYYY-MM"
    idempotency_key = Column(String, unique=True)  # blocks double-submits
    created_at = Column(DateTime(timezone=True), default=_now)

    customer = relationship("Customer", back_populates="payments")
