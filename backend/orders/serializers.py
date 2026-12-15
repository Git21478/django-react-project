from rest_framework import serializers

from integrations.constants import BASE_CURRENCY, SUPPORTED_CURRENCIES

from .models import Order, OrderItem, Payment


class OrderItemSerializer(serializers.ModelSerializer):
    product_id = serializers.IntegerField(read_only=True)

    class Meta:
        model = OrderItem
        fields = [
            "id",
            "product_id",
            "product_name",
            "product_price",
            "quantity",
            "total_price",
        ]


class PaymentSerializer(serializers.ModelSerializer):
    class Meta:
        model = Payment
        fields = [
            "id",
            "provider_payment_id",
            "status",
            "amount",
            "currency",
            "confirmation_url",
            "paid_at",
            "created_at",
        ]


class OrderSerializer(serializers.ModelSerializer):
    items = OrderItemSerializer(many=True, read_only=True)
    payment = serializers.SerializerMethodField()

    class Meta:
        model = Order
        fields = [
            "id",
            "status",
            "total_amount",
            "currency",
            "display_currency",
            "exchange_rate",
            "paid_at",
            "created_at",
            "items",
            "payment",
        ]

    def get_payment(self, obj):
        payments = list(obj.payments.all())
        if not payments:
            return None
        payment = max(payments, key=lambda item: item.created_at)
        return PaymentSerializer(payment).data


class CreateOrderSerializer(serializers.Serializer):
    display_currency = serializers.CharField(required=False, allow_blank=True)

    def validate_display_currency(self, value):
        if not value:
            return BASE_CURRENCY
        currency = value.upper()
        if currency not in (BASE_CURRENCY, *SUPPORTED_CURRENCIES):
            raise serializers.ValidationError("Неподдерживаемая валюта")
        return currency
