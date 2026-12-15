from django.contrib import admin

from .models import Order, OrderItem, OrderStatusEvent, Payment


class OrderItemInline(admin.TabularInline):
    model = OrderItem
    extra = 0
    readonly_fields = [
        "product",
        "product_name",
        "product_price",
        "quantity",
        "total_price",
    ]
    can_delete = False


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = [
        "id",
        "user",
        "status",
        "total_amount",
        "currency",
        "created_at",
    ]
    list_filter = ["status", "currency", "created_at"]
    readonly_fields = [
        "user",
        "session_key",
        "access_token",
        "total_amount",
        "currency",
        "display_currency",
        "exchange_rate",
        "paid_at",
        "paid_processed_at",
        "created_at",
        "updated_at",
    ]
    inlines = [OrderItemInline]


@admin.register(Payment)
class PaymentAdmin(admin.ModelAdmin):
    list_display = [
        "provider_payment_id",
        "order",
        "status",
        "amount",
        "currency",
        "created_at",
    ]
    list_filter = ["status", "provider", "currency"]
    readonly_fields = [
        "order",
        "provider",
        "provider_payment_id",
        "status",
        "amount",
        "currency",
        "confirmation_url",
        "idempotence_key",
        "raw_response",
        "paid_at",
        "created_at",
        "updated_at",
    ]


@admin.register(OrderStatusEvent)
class OrderStatusEventAdmin(admin.ModelAdmin):
    list_display = ["order", "from_status", "to_status", "created_at"]
    readonly_fields = [
        "order",
        "from_status",
        "to_status",
        "payload",
        "created_at",
    ]
