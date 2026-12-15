from decimal import Decimal
from unittest.mock import patch

import pytest
from django.core.cache import cache
from django.urls import reverse
from rest_framework import status

from integrations.clients.yookassa import RemotePayment
from integrations.models import ExchangeRate
from orders.models import Order, Payment
from orders.services import (
    PaymentMismatchError,
    apply_payment_status,
    process_paid_order_service,
    reconcile_pending_payments_service,
)

pytestmark = pytest.mark.django_db


class FakeYooKassaClient:
    def __init__(self, amount=Decimal("1000.00"), currency="RUB"):
        self.amount = amount
        self.currency = currency
        self.create_calls = 0
        self.get_calls = 0
        self.remote_status = Payment.Status.PENDING

    async def create_payment(
        self,
        order_id,
        amount,
        currency,
        idempotence_key,
        return_url,
        description="",
    ):
        self.create_calls += 1
        return RemotePayment(
            provider_payment_id=f"pay-{order_id}",
            status=self.remote_status,
            amount=amount,
            currency=currency,
            confirmation_url="http://localhost/mock-pay/checkout/pay",
            raw={"id": f"pay-{order_id}", "status": self.remote_status},
        )

    async def get_payment(self, provider_payment_id):
        self.get_calls += 1
        return RemotePayment(
            provider_payment_id=provider_payment_id,
            status=self.remote_status,
            amount=self.amount,
            currency=self.currency,
            confirmation_url="http://localhost/mock-pay/checkout/pay",
            raw={"id": provider_payment_id, "status": self.remote_status},
        )


@pytest.fixture
def fake_client():
    client = FakeYooKassaClient()
    with patch("orders.services.get_payment_client", return_value=client):
        yield client


@pytest.fixture
def guest_order(api_client, product1):
    api_client.post(
        reverse("cart-add-product"),
        {"product_id": product1.id},
        format="json",
    )
    created = api_client.post(reverse("order-list"), {}, format="json")
    return Order.objects.get(pk=created.data["id"])


class TestPaymentCreation:
    def test_create_payment_returns_confirmation_url(
        self, api_client, guest_order, fake_client
    ):
        response = api_client.post(
            reverse("order-pay", kwargs={"token": str(guest_order.access_token)})
        )

        assert response.status_code == status.HTTP_201_CREATED
        payment = Payment.objects.get()
        assert payment.status == Payment.Status.PENDING
        assert payment.confirmation_url
        guest_order.refresh_from_db()
        assert guest_order.status == Order.Status.PENDING_PAYMENT
        assert response.data["id"] == payment.id

    def test_repeated_pay_returns_same_active_payment(
        self, api_client, guest_order, fake_client
    ):
        url = reverse("order-pay", kwargs={"token": str(guest_order.access_token)})
        first = api_client.post(url)
        second = api_client.post(url)

        assert first.status_code == status.HTTP_201_CREATED
        assert second.status_code == status.HTTP_200_OK
        assert first.data["id"] == second.data["id"]
        assert fake_client.create_calls == 1
        assert Payment.objects.count() == 1

    def test_pay_after_webhook_paid_returns_400(
        self, api_client, guest_order, fake_client
    ):
        fake_client.remote_status = Payment.Status.SUCCEEDED
        response = api_client.post(
            reverse("order-pay", kwargs={"token": str(guest_order.access_token)})
        )
        assert response.status_code == status.HTTP_201_CREATED
        guest_order.refresh_from_db()
        assert guest_order.status == Order.Status.PAID

        second = api_client.post(
            reverse("order-pay", kwargs={"token": str(guest_order.access_token)})
        )
        assert second.status_code == status.HTTP_400_BAD_REQUEST

    def test_provider_error_returns_502(self, api_client, guest_order):
        class BrokenClient:
            async def create_payment(self, **kwargs):
                raise RuntimeError("provider down")

        with patch("orders.services.get_payment_client", return_value=BrokenClient()):
            response = api_client.post(
                reverse("order-pay", kwargs={"token": str(guest_order.access_token)})
            )
        assert response.status_code == status.HTTP_502_BAD_GATEWAY
        assert not Payment.objects.exists()

    def test_currency_rate_snapshot_on_order(self, api_client, product1):
        ExchangeRate.objects.create(currency="USD", rate=Decimal("100.000000"))
        cache.clear()
        api_client.post(
            reverse("cart-add-product"),
            {"product_id": product1.id},
            format="json",
        )
        response = api_client.post(
            reverse("order-list"),
            {"display_currency": "USD"},
            format="json",
        )
        assert response.status_code == status.HTTP_201_CREATED
        order = Order.objects.get()
        assert order.display_currency == "USD"
        assert order.exchange_rate == Decimal("100.000000")


class TestWebhook:
    def test_webhook_paid_updates_order_and_is_idempotent(
        self, api_client, guest_order, fake_client
    ):
        pay_url = reverse("order-pay", kwargs={"token": str(guest_order.access_token)})
        api_client.post(pay_url)
        payment = Payment.objects.get()
        fake_client.remote_status = Payment.Status.SUCCEEDED
        payload = {
            "event": "payment.succeeded",
            "object": {"id": payment.provider_payment_id},
        }

        first = api_client.post(reverse("payment-webhook"), payload, format="json")
        second = api_client.post(reverse("payment-webhook"), payload, format="json")

        assert first.status_code == status.HTTP_200_OK
        assert first.data["status"] == "processed"
        assert second.status_code == status.HTTP_200_OK
        assert second.data["status"] == "duplicate"
        payment.refresh_from_db()
        guest_order.refresh_from_db()
        assert payment.status == Payment.Status.SUCCEEDED
        assert guest_order.status == Order.Status.PAID
        assert guest_order.paid_at is not None
        assert fake_client.get_calls == 1

    def test_webhook_canceled_updates_order(self, api_client, guest_order, fake_client):
        api_client.post(
            reverse("order-pay", kwargs={"token": str(guest_order.access_token)})
        )
        payment = Payment.objects.get()
        fake_client.remote_status = Payment.Status.CANCELED
        response = api_client.post(
            reverse("payment-webhook"),
            {"event": "payment.canceled", "object": {"id": payment.provider_payment_id}},
            format="json",
        )
        assert response.status_code == status.HTTP_200_OK
        guest_order.refresh_from_db()
        assert guest_order.status == Order.Status.CANCELED

    def test_webhook_unknown_payment_ignored(self, api_client, fake_client):
        response = api_client.post(
            reverse("payment-webhook"),
            {"event": "payment.succeeded", "object": {"id": "unknown"}},
            format="json",
        )
        assert response.status_code == status.HTTP_200_OK
        assert response.data["status"] == "ignored"

    def test_webhook_amount_mismatch_returns_400(
        self, api_client, guest_order, fake_client
    ):
        api_client.post(
            reverse("order-pay", kwargs={"token": str(guest_order.access_token)})
        )
        payment = Payment.objects.get()
        fake_client.remote_status = Payment.Status.SUCCEEDED
        fake_client.amount = Decimal("1.00")
        response = api_client.post(
            reverse("payment-webhook"),
            {"event": "payment.succeeded", "object": {"id": payment.provider_payment_id}},
            format="json",
        )
        assert response.status_code == status.HTTP_400_BAD_REQUEST

    def test_invalid_webhook_returns_400(self, api_client):
        response = api_client.post(reverse("payment-webhook"), {}, format="json")
        assert response.status_code == status.HTTP_400_BAD_REQUEST


class TestTasksAndServices:
    def test_process_paid_order_is_idempotent(self, guest_order):
        guest_order.status = Order.Status.PAID
        guest_order.save(update_fields=["status"])
        assert process_paid_order_service(guest_order.pk) is True
        guest_order.refresh_from_db()
        assert guest_order.paid_processed_at is not None
        assert process_paid_order_service(guest_order.pk) is False

    def test_reconcile_pending_payments(self, api_client, guest_order, fake_client):
        api_client.post(
            reverse("order-pay", kwargs={"token": str(guest_order.access_token)})
        )
        payment = Payment.objects.get()
        from django.utils import timezone
        from datetime import timedelta

        Payment.objects.filter(pk=payment.pk).update(
            created_at=timezone.now() - timedelta(minutes=10)
        )
        fake_client.remote_status = Payment.Status.SUCCEEDED
        changed = reconcile_pending_payments_service()
        assert changed == 1
        payment.refresh_from_db()
        guest_order.refresh_from_db()
        assert payment.status == Payment.Status.SUCCEEDED
        assert guest_order.status == Order.Status.PAID

    def test_apply_payment_status_mismatch_raises(self, guest_order):
        payment = Payment.objects.create(
            order=guest_order,
            provider="mock",
            provider_payment_id="pay-mismatch",
            status=Payment.Status.PENDING,
            amount=Decimal("1000.00"),
            currency="RUB",
            idempotence_key="key",
        )
        remote = RemotePayment(
            provider_payment_id="pay-mismatch",
            status=Payment.Status.SUCCEEDED,
            amount=Decimal("999.00"),
            currency="RUB",
            confirmation_url="",
            raw={},
        )
        with pytest.raises(PaymentMismatchError):
            apply_payment_status(payment, remote)
