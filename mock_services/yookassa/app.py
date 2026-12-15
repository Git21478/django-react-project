import asyncio
import base64
import hmac
import os
import uuid
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation

import httpx
from fastapi import FastAPI, Header, HTTPException, Request
from fastapi.responses import HTMLResponse, JSONResponse, RedirectResponse

app = FastAPI(title="Mock YooKassa")

SHOP_ID = os.getenv("MOCK_SHOP_ID", "mock_shop")
SECRET_KEY = os.getenv("MOCK_SECRET_KEY", "mock_secret")
PUBLIC_URL = os.getenv("MOCK_PUBLIC_URL", "http://localhost/mock-pay").rstrip("/")
WEBHOOK_URL = os.getenv(
    "YOOKASSA_WEBHOOK_URL",
    "http://backend:8000/api/payments/webhook/",
)
AUTO_CONFIRM = os.getenv("MOCK_YOOKASSA_AUTO_CONFIRM", "false").lower() in (
    "true",
    "1",
)
AUTO_CONFIRM_DELAY = float(os.getenv("MOCK_YOOKASSA_AUTO_CONFIRM_DELAY", "3"))

PAYMENTS: dict[str, dict] = {}
IDEMPOTENCY: dict[str, str] = {}


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _check_auth(authorization: str | None):
    expected = base64.b64encode(f"{SHOP_ID}:{SECRET_KEY}".encode()).decode()
    if not authorization or not hmac.compare_digest(
        authorization, f"Basic {expected}"
    ):
        raise HTTPException(status_code=401, detail="Unauthorized")


def _public_payment(payment: dict) -> dict:
    result = {
        "id": payment["id"],
        "status": payment["status"],
        "paid": payment["paid"],
        "amount": payment["amount"],
        "confirmation": payment["confirmation"],
        "created_at": payment["created_at"],
        "description": payment.get("description", ""),
        "metadata": payment.get("metadata", {}),
        "test": True,
    }
    if payment.get("paid_at"):
        result["captured_at"] = payment["paid_at"]
    return result


def _find_payment(payment_id: str) -> dict:
    payment = PAYMENTS.get(payment_id)
    if payment is None:
        raise HTTPException(status_code=404, detail="Payment not found")
    return payment


async def _send_webhook(payment: dict, event_type: str):
    payload = {
        "type": event_type,
        "event": event_type,
        "object": _public_payment(payment),
    }
    headers = {
        "X-Mock-Event-Id": f"{payment['id']}:{event_type}",
    }
    try:
        async with httpx.AsyncClient(timeout=5) as client:
            await client.post(WEBHOOK_URL, json=payload, headers=headers)
    except Exception:
        pass


async def _finish_payment(payment: dict, status: str):
    if payment["status"] != "pending":
        return
    payment["status"] = status
    payment["paid"] = status == "succeeded"
    payment["paid_at"] = _now() if status == "succeeded" else None
    event_type = "payment.succeeded" if status == "succeeded" else "payment.canceled"
    await _send_webhook(payment, event_type)


async def _auto_confirm_later(payment_id: str):
    await asyncio.sleep(AUTO_CONFIRM_DELAY)
    payment = PAYMENTS.get(payment_id)
    if payment is not None:
        await _finish_payment(payment, "succeeded")


@app.get("/healthz")
async def healthz():
    return {"status": "ok"}


@app.post("/v3/payments")
async def create_payment(
    request: Request,
    authorization: str | None = Header(default=None),
    idempotence_key: str | None = Header(default=None, alias="Idempotence-Key"),
):
    _check_auth(authorization)
    if not idempotence_key:
        raise HTTPException(status_code=400, detail="Idempotence-Key required")
    if idempotence_key in IDEMPOTENCY:
        payment_id = IDEMPOTENCY[idempotence_key]
        return JSONResponse(_public_payment(PAYMENTS[payment_id]))

    body = await request.json()
    amount = body.get("amount") or {}
    try:
        Decimal(str(amount.get("value", "0")))
    except InvalidOperation:
        raise HTTPException(status_code=400, detail="Invalid amount")
    currency = amount.get("currency")
    if not currency:
        raise HTTPException(status_code=400, detail="Currency required")
    confirmation = body.get("confirmation") or {}
    return_url = confirmation.get("return_url")
    if not return_url:
        raise HTTPException(status_code=400, detail="return_url required")

    payment_id = str(uuid.uuid4())
    payment = {
        "id": payment_id,
        "status": "pending",
        "paid": False,
        "amount": {"value": f"{Decimal(str(amount['value'])):.2f}", "currency": currency},
        "confirmation": {
            "type": "redirect",
            "confirmation_url": f"{PUBLIC_URL}/mock/checkout/{payment_id}",
            "return_url": return_url,
        },
        "created_at": _now(),
        "paid_at": None,
        "description": body.get("description", ""),
        "metadata": body.get("metadata", {}),
    }
    PAYMENTS[payment_id] = payment
    IDEMPOTENCY[idempotence_key] = payment_id
    if AUTO_CONFIRM:
        asyncio.create_task(_auto_confirm_later(payment_id))
    return JSONResponse(_public_payment(payment))


@app.get("/v3/payments/{payment_id}")
async def get_payment(
    payment_id: str,
    authorization: str | None = Header(default=None),
):
    _check_auth(authorization)
    return JSONResponse(_public_payment(_find_payment(payment_id)))


@app.get("/mock/checkout/{payment_id}", response_class=HTMLResponse)
async def checkout_page(payment_id: str):
    payment = PAYMENTS.get(payment_id)
    if payment is None:
        raise HTTPException(status_code=404, detail="Payment not found")
    status = payment["status"]
    amount = payment["amount"]
    if status == "pending":
        actions = f"""
        <form method="post" action="{PUBLIC_URL}/mock/checkout/{payment_id}/confirm">
          <button type="submit">Оплатить (демо)</button>
        </form>
        <form method="post" action="{PUBLIC_URL}/mock/checkout/{payment_id}/cancel">
          <button type="submit">Отменить</button>
        </form>
        """
    else:
        actions = f"<p>Статус платежа: <b>{status}</b></p>"
    html = f"""
    <!doctype html>
    <html lang="ru">
    <head><meta charset="utf-8"><title>Демо-оплата</title></head>
    <body>
      <h1>Демо-оплата ЮKassa</h1>
      <p>Реальные деньги не списываются.</p>
      <p>Сумма: {amount['value']} {amount['currency']}</p>
      {actions}
    </body>
    </html>
    """
    return HTMLResponse(html)


@app.post("/mock/checkout/{payment_id}/confirm")
async def confirm_payment(payment_id: str):
    payment = _find_payment(payment_id)
    await _finish_payment(payment, "succeeded")
    return RedirectResponse(payment["confirmation"]["return_url"], status_code=303)


@app.post("/mock/checkout/{payment_id}/cancel")
async def cancel_payment(payment_id: str):
    payment = _find_payment(payment_id)
    await _finish_payment(payment, "canceled")
    return RedirectResponse(payment["confirmation"]["return_url"], status_code=303)
