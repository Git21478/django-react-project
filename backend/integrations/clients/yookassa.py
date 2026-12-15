from dataclasses import dataclass
from decimal import Decimal

import httpx
from django.conf import settings


class YooKassaError(Exception):
    pass


@dataclass
class RemotePayment:
    provider_payment_id: str
    status: str
    amount: Decimal
    currency: str
    confirmation_url: str
    raw: dict


def parse_payment(data: dict) -> RemotePayment:
    amount_data = data.get("amount") or {}
    confirmation = data.get("confirmation") or {}
    try:
        amount = Decimal(str(amount_data.get("value", "0")))
    except Exception as exc:
        raise YooKassaError("Invalid payment amount") from exc
    return RemotePayment(
        provider_payment_id=str(data["id"]),
        status=str(data.get("status", "")),
        amount=amount,
        currency=str(amount_data.get("currency", "RUB")),
        confirmation_url=str(confirmation.get("confirmation_url", "")),
        raw=data,
    )


class YooKassaClient:
    def __init__(
        self,
        base_url: str | None = None,
        shop_id: str | None = None,
        secret_key: str | None = None,
        timeout: float | None = None,
        transport: httpx.AsyncBaseTransport | None = None,
    ):
        raw_base_url = (base_url or settings.YOOKASSA_API_URL).rstrip("/")
        if raw_base_url.endswith("/v3"):
            raw_base_url = raw_base_url[:-3]
        self.base_url = raw_base_url
        self.shop_id = shop_id or settings.YOOKASSA_SHOP_ID
        self.secret_key = secret_key or settings.YOOKASSA_SECRET_KEY
        self.timeout = timeout or settings.YOOKASSA_TIMEOUT
        self.transport = transport

    def _client(self) -> httpx.AsyncClient:
        return httpx.AsyncClient(
            timeout=self.timeout,
            transport=self.transport,
            auth=httpx.BasicAuth(self.shop_id, self.secret_key),
        )

    async def create_payment(
        self,
        order_id: int,
        amount: Decimal,
        currency: str,
        idempotence_key: str,
        return_url: str,
        description: str = "",
    ) -> RemotePayment:
        payload = {
            "amount": {"value": f"{amount:.2f}", "currency": currency},
            "capture": True,
            "confirmation": {"type": "redirect", "return_url": return_url},
            "description": description or f"Заказ №{order_id}",
            "metadata": {"order_id": str(order_id)},
        }
        try:
            async with self._client() as client:
                response = await client.post(
                    f"{self.base_url}/v3/payments",
                    json=payload,
                    headers={"Idempotence-Key": idempotence_key},
                )
                response.raise_for_status()
        except httpx.HTTPError as exc:
            raise YooKassaError(str(exc)) from exc
        return parse_payment(response.json())

    async def get_payment(self, provider_payment_id: str) -> RemotePayment:
        try:
            async with self._client() as client:
                response = await client.get(
                    f"{self.base_url}/v3/payments/{provider_payment_id}"
                )
                response.raise_for_status()
        except httpx.HTTPError as exc:
            raise YooKassaError(str(exc)) from exc
        return parse_payment(response.json())


def get_yookassa_client() -> YooKassaClient:
    return YooKassaClient()
