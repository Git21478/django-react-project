from django.shortcuts import get_object_or_404
from rest_framework import status
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import Order
from .serializers import CreateOrderSerializer, OrderSerializer, PaymentSerializer
from .services import (
    EmptyCartError,
    InvalidCurrencyError,
    InvalidWebhookError,
    OrderAlreadyPaidError,
    OrderError,
    OrderNotPayableError,
    PaymentInProgressError,
    PaymentMismatchError,
    PaymentProviderError,
    create_order_from_cart,
    create_payment_for_order,
    handle_payment_webhook,
)


class OrderListCreateView(APIView):
    permission_classes = [AllowAny]

    def get(self, request):
        if not request.user.is_authenticated:
            return Response(
                {"detail": "Необходима аутентификация"},
                status=status.HTTP_403_FORBIDDEN,
            )
        orders = (
            Order.objects.filter(user=request.user)
            .prefetch_related("items", "payments")
            .order_by("-created_at")
        )
        return Response(OrderSerializer(orders, many=True).data)

    def post(self, request):
        serializer = CreateOrderSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            order = create_order_from_cart(
                request,
                display_currency=serializer.validated_data.get("display_currency"),
            )
        except (EmptyCartError, InvalidCurrencyError) as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        order = Order.objects.prefetch_related("items", "payments").get(pk=order.pk)
        data = OrderSerializer(order).data
        data["access_token"] = str(order.access_token)
        data["order_url"] = f"/orders/{order.access_token}"
        response = Response(data, status=status.HTTP_201_CREATED)
        response["Cache-Control"] = "no-store"
        return response


class OrderDetailView(APIView):
    permission_classes = [AllowAny]

    def get(self, request, token):
        order = get_object_or_404(
            Order.objects.prefetch_related("items", "payments"),
            access_token=token,
        )
        response = Response(OrderSerializer(order).data)
        response["Cache-Control"] = "no-store"
        return response


class PayOrderView(APIView):
    permission_classes = [AllowAny]

    def post(self, request, token):
        order = get_object_or_404(Order, access_token=token)
        try:
            payment, created = create_payment_for_order(order)
        except OrderAlreadyPaidError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        except OrderNotPayableError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        except PaymentInProgressError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_409_CONFLICT)
        except (PaymentProviderError, PaymentMismatchError) as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_502_BAD_GATEWAY)
        except OrderError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        return Response(
            PaymentSerializer(payment).data,
            status=status.HTTP_201_CREATED if created else status.HTTP_200_OK,
        )


class PaymentWebhookView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []

    def post(self, request):
        try:
            result = handle_payment_webhook(request.data)
        except InvalidWebhookError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        except PaymentMismatchError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        except PaymentProviderError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_502_BAD_GATEWAY)
        return Response(result, status=status.HTTP_200_OK)
