# TiffinTrack Backend

FastAPI + SQLite backend for managing daily tiffin deliveries, customer-specific pricing with historical snapshots, monthly billing, payment tracking, and PDF/Excel reports.

## Setup & Run

```bash
python -m venv .venv
# Windows PowerShell:
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn app.main:app --reload
```

Default seeded user (override with `ADMIN_NAME`, `ADMIN_EMAIL`, `ADMIN_PASSWORD`):
- Email: `mom@tiffintrack.local`
- Password: `tiffin123`

## API Endpoints

- **Auth (`/auth`)**: `POST /auth/login`, `GET /auth/me`, `POST /auth/change-password`
- **Customers (`/customers`)**: `GET /customers`, `POST /customers`, `GET /customers/{id}`, `PUT /customers/{id}`, `PATCH /customers/{id}/status`, `GET /customers/{id}/history`, `DELETE /customers/{id}`
- **Daily Tiffins (`/tiffin`)**: `GET /tiffin?date=YYYY-MM-DD`, `PUT /tiffin?date=YYYY-MM-DD`, `GET /tiffin/calendar?year=YYYY&month=M`
- **Billing (`/billing`)**: `GET /billing?year=YYYY&month=M`, `GET /billing/{customer_id}?year=YYYY&month=M`, `GET /billing/{customer_id}/pdf`, `GET /billing/export/pdf`, `GET /billing/export/excel`
- **Payments (`/payments`)**: `GET /payments`, `POST /payments` (supports `idempotency_key`), `GET /payments/{id}`, `PUT /payments/{id}`, `DELETE /payments/{id}`
- **Reports (`/reports`)**: `GET /reports/dashboard`, `GET /reports/yearly`, `GET /reports/outstanding`, `GET /reports/monthly/pdf`, `GET /reports/monthly/excel`, `GET /reports/customer/{customer_id}/pdf`
- **Health**: `GET /health`

## Tests

```bash
pytest
```
