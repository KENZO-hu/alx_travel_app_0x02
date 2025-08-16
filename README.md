# ALX Travel App 0x02 — Chapa Payment Integration

This project demonstrates integrating the **Chapa** payment gateway into a Django travel booking app: payment initiation, verification, status handling, and background email notifications via Celery.

## Features
- Secure credential loading from `.env` (`CHAPA_SECRET_KEY`)
- Models for `Booking` and `Payment`
- API endpoints:
  - `POST /api/payments/initiate/` — create booking and start a Chapa payment; returns `checkout_url`
  - `GET  /api/payments/verify/?tx_ref=...` — verify status; updates `Payment` and triggers confirmation email
- Transaction logs stored in JSON fields for traceability
- Celery task to send confirmation email on success
- PostgreSQL-ready via `DATABASE_URL` (falls back to SQLite for local testing)

## Quickstart
```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux:
source .venv/bin/activate
pip install -r requirements.txt

# Configure env
cp .env.example .env
# Edit .env to set CHAPA_SECRET_KEY and optionally DATABASE_URL

python manage.py migrate
python manage.py runserver
```

### Start Celery (for background emails)
In a separate terminal:
```bash
celery -A alx_travel_app.celery_app worker -l info
```
*(Requires Redis running if you set `CELERY_BROKER_URL` to Redis.)*

## API Usage

### 1) Initiate Payment
`POST /api/payments/initiate/`

**Request JSON**
```json
{
  "user_email": "alice@example.com",
  "listing_name": "Addis Ababa City Tour",
  "amount": 150.00,
  "currency": "ETB",
  "first_name": "Alice",
  "last_name": "Doe",
  "callback_url": "https://yourapp.test/payments/callback",
  "return_url": "https://yourapp.test/thank-you"
}
```

**Response (success)**
```json
{
  "status": "success",
  "checkout_url": "https://checkout.chapa.co/pay/....",
  "tx_ref": "TRX-xxxxxxxxxxxxxxxx",
  "booking_id": 1
}
```

### 2) Verify Payment
`GET /api/payments/verify/?tx_ref=TRX-xxxxxxxxxxxxxxxx`

**Response (success)**
```json
{
  "status": "success",
  "message": "Payment verified",
  "booking_id": 1
}
```

## Testing with Chapa Sandbox
- Set `CHAPA_SECRET_KEY` to your sandbox secret key.
- Use the returned `checkout_url` to complete a test payment.
- Call the verify endpoint with the provided `tx_ref`.
- Check `admin/` (enable superuser) or DB to see `Payment.status` updates and logs in `raw_initialize` / `raw_verify`.

## Notes
- Email uses console backend by default. Configure SMTP in `.env` for real emails.
- Error paths flag payments as `Failed` and keep raw responses for debugging.
- The code uses straightforward function-based views to keep dependencies minimal.

## Admin
```bash
python manage.py createsuperuser
# Visit /admin to view bookings and payments
```

## Repository Layout
```
alx_travel_app/
  manage.py
  alx_travel_app/
    settings.py
    urls.py
    celery_app.py
  listings/
    models.py
    views.py
    urls.py
    tasks.py
  requirements.txt
  .env.example
  README.md
```
