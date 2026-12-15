from datetime import timedelta
from decimal import Decimal

from asgiref.sync import async_to_sync
from django.conf import settings
from django.core.cache import cache
from django.core.mail import send_mail
from django.db import transaction
from django.utils import timezone

from integrations.constants import (
    BASE_CURRENCY,
    PAYMENT_CREATE_LOCK_KEY,
    PROCESS_PAID_ORDER_LOCK_KEY,
    RECONCILE_LOCK_KEY,
    SUPPORTED_CURRENCIES,
    WEBHOOK_EVENT_KEY,
)
from integrations.locks import LockNotAcquired, cache_lock
from integrations.services import get_rate
from products.models import Cart, CartProduct

from .models import Order, OrderItem, OrderStatusEvent, Payment


class OrderError(Exception):
    pass


class EmptyCartError(OrderError):
    pass


class InvalidCurrencyError(OrderError):
    pass


class OrderAlreadyPaidError(OrderError):
    pass


class OrderNotPayableError(OrderError):
    pass


class PaymentInProgressError(OrderError):
    pass


class PaymentProviderError(OrderError):
    pass


class PaymentMismatchError(OrderError):
    pass


class InvalidWebhookError(OrderError):
    pass


ALLOWED_WEBHOOK_EVENTS = frozenset(
    {
        "payment.succeeded",
        "payment.canceled",
        "payment.waiting_for_capture",
    }
)
MAX_PROCESS_PAID_ORDER_ATTEMPTS = 3


def get_active_cart_for_update(request) -> Cart | None:
    if request.user.is_authenticated:
        return (
            Cart.objects.select_for_update()
            .filter(user=request.user)
            .first()
        )
    session_key = request.session.session_key
    if not session_key:
        return None
    return (
        Cart.objects.select_for_update()
        .filter(session_key=session_key, user__isnull=True)
        .first()
    )


@transaction.atomic
def create_order_from_cart(request, display_currency: str | None = None) -> Order:
    cart = get_active_cart_for_update(request)
    if cart is None:
        raise EmptyCartError("Корзина пуста")

    cart_products = list(
        CartProduct.objects.select_for_update()
        .filter(cart=cart)
        .select_related("product")
    )
    if not cart_products:
        raise EmptyCartError("Корзина пуста")

    currency = (display_currency or BASE_CURRENCY).upper()
    if currency not in (BASE_CURRENCY, *SUPPORTED_CURRENCIES):
        raise InvalidCurrencyError("Неподдерживаемая валюта")

    exchange_rate = None
    if currency != BASE_CURRENCY:
        exchange_rate = get_rate(currency)
        if exchange_rate is None:
            raise InvalidCurrencyError("Курс валюты недоступен")

    total_amount = Decimal("0.00")
    items = []
    for cart_product in cart_products:
        product = cart_product.product
        line_total = product.price * cart_product.quantity
        total_amount += line_total
        items.append(
            OrderItem(
                product=product,
                product_name=product.name,
                product_price=product.price,
                quantity=cart_product.quantity,
                total_price=line_total,
            )
        )

    order = Order.objects.create(
        user=request.user if request.user.is_authenticated else None,
        session_key=(
            None
            if request.user.is_authenticated
            else request.session.session_key
        ),
        status=Order.Status.CREATED,
        total_amount=total_amount,
        currency=BASE_CURRENCY,
        display_currency=currency if currency != BASE_CURRENCY else None,
        exchange_rate=exchange_rate,
    )
    for item in items:
        item.order = order
    OrderItem.objects.bulk_create(items)
    OrderStatusEvent.objects.create(
        order=order,
        from_status="",
        to_status=Order.Status.CREATED,
    )
    CartProduct.objects.filter(cart=cart).delete()
    return order


def _record_status_change(
    order: Order,
    new_status: str,
    payload: dict | None = None,
    extra_update_fields: tuple[str, ...] = (),
):
    old_status = order.status
    order.status = new_status
    update_fields = ["status", "updated_at", *extra_update_fields]
    order.save(update_fields=update_fields)
    OrderStatusEvent.objects.create(
        order=order,
        from_status=old_status,
        to_status=new_status,
        payload=payload or {},
    )


def get_payment_client():
    from integrations.clients.yookassa import get_yookassa_client

    return get_yookassa_client()


def _build_return_url(order: Order) -> str:
    template = settings.YOOKASSA_RETURN_URL
    return template.format(token=str(order.access_token))


def _schedule_paid_order(order_id: int):
    def enqueue():
        from .tasks import process_paid_order

        process_paid_order.delay(order_id)

    transaction.on_commit(enqueue)


def create_payment_for_order(order: Order) -> tuple[Payment, bool]:
    if order.status == Order.Status.PAID:
        raise OrderAlreadyPaidError("Заказ уже оплачен")
    if order.status == Order.Status.CANCELED:
        raise OrderNotPayableError("Заказ отменён")

    lock_key = PAYMENT_CREATE_LOCK_KEY.format(order_id=order.pk)
    try:
        with cache_lock(lock_key, timeout=120):
            with transaction.atomic():
                locked_order = Order.objects.select_for_update().get(pk=order.pk)
                if locked_order.status == Order.Status.PAID:
                    raise OrderAlreadyPaidError("Заказ уже оплачен")
                if locked_order.status == Order.Status.CANCELED:
                    raise OrderNotPayableError("Заказ отменён")
                existing = locked_order.payments.filter(
                    status__in=Payment.ACTIVE_STATUSES
                ).first()
                if existing:
                    return existing, False

                attempt_number = locked_order.payments.count() + 1
                idempotence_key = f"order-{locked_order.pk}-attempt-{attempt_number}"
                client = get_payment_client()
                try:
                    remote = async_to_sync(client.create_payment)(
                        order_id=locked_order.pk,
                        amount=locked_order.total_amount,
                        currency=locked_order.currency,
                        idempotence_key=idempotence_key,
                        return_url=_build_return_url(locked_order),
                    )
                except Exception as exc:
                    raise PaymentProviderError("Платёжный провайдер недоступен") from exc

                if (
                    remote.amount != locked_order.total_amount
                    or remote.currency != locked_order.currency
                ):
                    raise PaymentMismatchError("Сумма платежа не совпадает с заказом")

                status = remote.status
                if status not in Payment.Status.values:
                    status = Payment.Status.PENDING
                paid_at = timezone.now() if status == Payment.Status.SUCCEEDED else None
                payment = Payment.objects.create(
                    order=locked_order,
                    provider=settings.PAYMENTS_MODE,
                    provider_payment_id=remote.provider_payment_id,
                    status=status,
                    amount=remote.amount,
                    currency=remote.currency,
                    confirmation_url=remote.confirmation_url,
                    idempotence_key=idempotence_key,
                    raw_response=remote.raw,
                    paid_at=paid_at,
                )
                if status == Payment.Status.SUCCEEDED:
                    locked_order.paid_at = paid_at
                    _record_status_change(
                        locked_order,
                        Order.Status.PAID,
                        {"payment_id": payment.pk},
                        extra_update_fields=("paid_at",),
                    )
                    _schedule_paid_order(locked_order.pk)
                elif status == Payment.Status.CANCELED:
                    if locked_order.status == Order.Status.CREATED:
                        _record_status_change(
                            locked_order,
                            Order.Status.CANCELED,
                            {"payment_id": payment.pk},
                        )
                elif locked_order.status == Order.Status.CREATED:
                    _record_status_change(
                        locked_order,
                        Order.Status.PENDING_PAYMENT,
                        {"payment_id": payment.pk},
                    )
                return payment, True
    except LockNotAcquired as exc:
        raise PaymentInProgressError("Платёж уже создаётся") from exc


@transaction.atomic
def apply_payment_status(payment: Payment, remote) -> bool:
    locked_payment = (
        Payment.objects.select_for_update()
        .select_related("order")
        .get(pk=payment.pk)
    )
    locked_order = Order.objects.select_for_update().get(pk=locked_payment.order_id)

    if (
        remote.amount != locked_payment.amount
        or remote.currency != locked_payment.currency
    ):
        raise PaymentMismatchError("Сумма платежа не совпадает с заказом")

    if remote.status not in Payment.Status.values:
        return False
    terminal_statuses = (Payment.Status.SUCCEEDED, Payment.Status.CANCELED)
    if (
        locked_payment.status in terminal_statuses
        and remote.status != locked_payment.status
    ):
        return False

    old_payment_status = locked_payment.status
    old_order_status = locked_order.status
    now = timezone.now()

    changed = False
    if locked_payment.status != remote.status:
        locked_payment.status = remote.status
        if remote.status == Payment.Status.SUCCEEDED and not locked_payment.paid_at:
            locked_payment.paid_at = now
        locked_payment.raw_response = remote.raw
        locked_payment.confirmation_url = remote.confirmation_url or locked_payment.confirmation_url
        locked_payment.save()
        changed = True
    else:
        locked_payment.raw_response = remote.raw
        locked_payment.save(update_fields=["raw_response", "updated_at"])

    should_schedule = False
    if (
        remote.status == Payment.Status.SUCCEEDED
        and locked_order.status != Order.Status.PAID
    ):
        locked_order.paid_at = locked_order.paid_at or now
        _record_status_change(
            locked_order,
            Order.Status.PAID,
            {"payment_id": locked_payment.pk},
            extra_update_fields=("paid_at",),
        )
        changed = True
        should_schedule = True
    elif (
        remote.status == Payment.Status.CANCELED
        and locked_order.status not in (Order.Status.PAID, Order.Status.CANCELED)
    ):
        _record_status_change(
            locked_order,
            Order.Status.CANCELED,
            {"payment_id": locked_payment.pk},
        )
        changed = True

    if (
        remote.status == Payment.Status.SUCCEEDED
        and locked_order.status == Order.Status.PAID
        and locked_order.paid_processed_at is None
        and (
            old_payment_status != Payment.Status.SUCCEEDED
            or old_order_status != Order.Status.PAID
        )
    ):
        should_schedule = True

    if should_schedule:
        _schedule_paid_order(locked_order.pk)
    return changed


def handle_payment_webhook(payload) -> dict:
    if not isinstance(payload, dict):
        raise InvalidWebhookError("Некорректное событие")
    event_type = payload.get("event") or payload.get("type")
    event_object = payload.get("object") or {}
    if not isinstance(event_type, str) or not isinstance(event_object, dict):
        raise InvalidWebhookError("Некорректное событие")
    provider_payment_id = event_object.get("id")
    if not event_type or not provider_payment_id:
        raise InvalidWebhookError("Некорректное событие")
    if event_type not in ALLOWED_WEBHOOK_EVENTS:
        return {"status": "ignored"}

    payment = (
        Payment.objects.select_related("order")
        .filter(provider_payment_id=str(provider_payment_id))
        .first()
    )
    if payment is None:
        return {"status": "ignored"}

    webhook_event_key = WEBHOOK_EVENT_KEY.format(
        payment_key=provider_payment_id,
        event_type=event_type,
    )
    if cache.get(webhook_event_key):
        return {"status": "duplicate"}

    client = get_payment_client()
    try:
        remote = async_to_sync(client.get_payment)(str(provider_payment_id))
    except Exception as exc:
        raise PaymentProviderError("Не удалось проверить платёж") from exc

    changed = apply_payment_status(payment, remote)
    if remote.status in (Payment.Status.SUCCEEDED, Payment.Status.CANCELED):
        cache.set(webhook_event_key, "1", timeout=60 * 60 * 24)
    return {"status": "processed" if changed else "ignored"}


def process_paid_order_service(order_id: int) -> bool:
    lock_key = PROCESS_PAID_ORDER_LOCK_KEY.format(order_id=order_id)
    try:
        with cache_lock(lock_key, timeout=120):
            now = timezone.now()
            with transaction.atomic():
                order = (
                    Order.objects.select_for_update()
                    .filter(pk=order_id)
                    .first()
                )
                if order is None or order.status != Order.Status.PAID:
                    return False
                if order.paid_processed_at is not None:
                    return False
                if (
                    order.paid_processing_attempts
                    >= MAX_PROCESS_PAID_ORDER_ATTEMPTS
                ):
                    order.paid_processed_at = now
                    order.save(
                        update_fields=["paid_processed_at", "updated_at"]
                    )
                    return False
                order.paid_processing_attempts += 1
                order.save(
                    update_fields=["paid_processing_attempts", "updated_at"]
                )
                email = order.user.email if order.user else ""

            if email:
                send_mail(
                    subject=f"Заказ №{order.pk} оплачен",
                    message=f"Ваш заказ №{order.pk} успешно оплачен.",
                    from_email=settings.DEFAULT_FROM_EMAIL,
                    recipient_list=[email],
                    fail_silently=False,
                )
            updated = Order.objects.filter(
                pk=order_id,
                status=Order.Status.PAID,
                paid_processed_at__isnull=True,
            ).update(paid_processed_at=now, updated_at=now)
            return bool(updated)
    except LockNotAcquired:
        return False


async def _fetch_remote_payments(client, provider_ids: list[str]) -> list:
    import asyncio

    semaphore = asyncio.Semaphore(5)

    async def fetch_one(provider_id: str):
        async with semaphore:
            try:
                return await client.get_payment(provider_id)
            except Exception:
                return None

    return await asyncio.gather(*(fetch_one(pid) for pid in provider_ids))


def reconcile_pending_payments_service() -> int:
    try:
        with cache_lock(RECONCILE_LOCK_KEY, timeout=180):
            cutoff = timezone.now() - timedelta(minutes=2)
            payments = list(
                Payment.objects.filter(
                    status__in=Payment.ACTIVE_STATUSES,
                    created_at__lte=cutoff,
                ).order_by("created_at", "pk")[:20]
            )
            changed = 0
            if payments:
                client = get_payment_client()
                results = async_to_sync(_fetch_remote_payments)(
                    client,
                    [item.provider_payment_id for item in payments],
                )
                for payment, remote in zip(payments, results):
                    if remote is None:
                        continue
                    try:
                        if apply_payment_status(payment, remote):
                            changed += 1
                    except OrderError:
                        continue
            unprocessed_orders = (
                Order.objects.filter(
                    status=Order.Status.PAID,
                    paid_processed_at__isnull=True,
                )
                .order_by("created_at", "pk")
                .values_list("pk", flat=True)[:20]
            )
            for order_id in unprocessed_orders:
                _schedule_paid_order(order_id)
            return changed
    except LockNotAcquired:
        return 0
