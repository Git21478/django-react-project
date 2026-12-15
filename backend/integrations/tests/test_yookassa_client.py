import asyncio
from decimal import Decimal

import httpx

from integrations.clients.yookassa import YooKassaClient


def make_client(captured):
    def handler(request: httpx.Request):
        captured.append(request)
        if request.method == "POST":
            return httpx.Response(
                200,
                json={
                    "id": "pay-1",
                    "status": "pending",
                    "amount": {"value": "100.00", "currency": "RUB"},
                    "confirmation": {"confirmation_url": "http://example.test/pay"},
                },
            )
        return httpx.Response(
            200,
            json={
                "id": "pay-1",
                "status": "succeeded",
                "amount": {"value": "100.00", "currency": "RUB"},
                "confirmation": {"confirmation_url": "http://example.test/pay"},
            },
        )

    return YooKassaClient(
        base_url="https://api.yookassa.ru/v3",
        shop_id="123",
        secret_key="test_secret",
        transport=httpx.MockTransport(handler),
    )


def test_yookassa_urls_are_not_doubled():
    captured = []
    client = make_client(captured)
    asyncio.run(
        client.create_payment(
            order_id=1,
            amount=Decimal("100.00"),
            currency="RUB",
            idempotence_key="order-1-attempt-1",
            return_url="http://localhost/orders/token",
        )
    )
    asyncio.run(client.get_payment("pay-1"))

    assert str(captured[0].url) == "https://api.yookassa.ru/v3/payments"
    assert captured[0].headers["Idempotence-Key"] == "order-1-attempt-1"
    assert str(captured[1].url) == "https://api.yookassa.ru/v3/payments/pay-1"


def test_yookassa_mock_base_url():
    captured = []
    client = make_client(captured)
    client.base_url = "http://mock-yookassa:8080"
    asyncio.run(client.get_payment("pay-1"))
    assert str(captured[0].url) == "http://mock-yookassa:8080/v3/payments/pay-1"
