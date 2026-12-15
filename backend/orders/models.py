import uuid

from django.conf import settings
from django.db import models

from products.models import Product


class Order(models.Model):
    class Status(models.TextChoices):
        CREATED = "created", "Создан"
        PENDING_PAYMENT = "pending_payment", "Ожидает оплаты"
        PAID = "paid", "Оплачен"
        CANCELED = "canceled", "Отменён"

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="orders",
        verbose_name="Пользователь",
    )
    session_key = models.CharField(
        max_length=40,
        null=True,
        blank=True,
        db_index=True,
        verbose_name="Сессия",
    )
    access_token = models.UUIDField(
        default=uuid.uuid4,
        unique=True,
        editable=False,
        verbose_name="Токен доступа",
    )
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.CREATED,
        db_index=True,
        verbose_name="Статус",
    )
    total_amount = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        verbose_name="Сумма",
    )
    currency = models.CharField(max_length=3, default="RUB", verbose_name="Валюта")
    display_currency = models.CharField(
        max_length=3,
        null=True,
        blank=True,
        verbose_name="Валюта отображения",
    )
    exchange_rate = models.DecimalField(
        max_digits=18,
        decimal_places=6,
        null=True,
        blank=True,
        verbose_name="Курс валюты",
    )
    paid_at = models.DateTimeField(null=True, blank=True, verbose_name="Дата оплаты")
    paid_processed_at = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name="Дата обработки оплаты",
    )
    paid_processing_attempts = models.PositiveSmallIntegerField(
        default=0,
        verbose_name="Попытки обработки оплаты",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Заказ"
        verbose_name_plural = "Заказы"
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["user", "-created_at"]),
            models.Index(fields=["session_key", "-created_at"]),
        ]

    def __str__(self):
        return f"Заказ {self.pk}"


class OrderItem(models.Model):
    order = models.ForeignKey(
        Order,
        on_delete=models.CASCADE,
        related_name="items",
        verbose_name="Заказ",
    )
    product = models.ForeignKey(
        Product,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="order_items",
        verbose_name="Товар",
    )
    product_name = models.CharField(max_length=100, verbose_name="Название товара")
    product_price = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        verbose_name="Цена товара",
    )
    quantity = models.PositiveIntegerField(default=1, verbose_name="Количество")
    total_price = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        verbose_name="Стоимость",
    )

    class Meta:
        verbose_name = "Товар в заказе"
        verbose_name_plural = "Товары в заказе"
        constraints = [
            models.UniqueConstraint(
                fields=["order", "product"],
                name="unique_order_product",
            )
        ]

    def __str__(self):
        return f"{self.product_name} x {self.quantity}"


class Payment(models.Model):
    class Status(models.TextChoices):
        PENDING = "pending", "Ожидает"
        WAITING_FOR_CAPTURE = "waiting_for_capture", "Ожидает подтверждения"
        SUCCEEDED = "succeeded", "Успешно"
        CANCELED = "canceled", "Отменён"

    ACTIVE_STATUSES = (Status.PENDING, Status.WAITING_FOR_CAPTURE)

    order = models.ForeignKey(
        Order,
        on_delete=models.CASCADE,
        related_name="payments",
        verbose_name="Заказ",
    )
    provider = models.CharField(max_length=32, default="yookassa_test")
    provider_payment_id = models.CharField(
        max_length=128,
        unique=True,
        verbose_name="ID платежа у провайдера",
    )
    status = models.CharField(
        max_length=32,
        choices=Status.choices,
        default=Status.PENDING,
        db_index=True,
        verbose_name="Статус",
    )
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    currency = models.CharField(max_length=3, default="RUB")
    confirmation_url = models.URLField(max_length=1000, blank=True, default="")
    idempotence_key = models.CharField(max_length=128)
    raw_response = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    paid_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        verbose_name = "Платёж"
        verbose_name_plural = "Платежи"
        ordering = ["-created_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["order"],
                condition=models.Q(
                    status__in=["pending", "waiting_for_capture"]
                ),
                name="unique_active_payment_per_order",
            )
        ]

    def __str__(self):
        return f"Платёж {self.provider_payment_id}"


class OrderStatusEvent(models.Model):
    order = models.ForeignKey(
        Order,
        on_delete=models.CASCADE,
        related_name="status_events",
        verbose_name="Заказ",
    )
    from_status = models.CharField(max_length=20, blank=True, default="")
    to_status = models.CharField(max_length=20)
    payload = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Событие статуса заказа"
        verbose_name_plural = "События статусов заказов"
        ordering = ["created_at"]

    def __str__(self):
        return f"{self.order_id}: {self.from_status} -> {self.to_status}"
