from django.urls import path

from . import views

urlpatterns = [
    path("orders/", views.OrderListCreateView.as_view(), name="order-list"),
    path(
        "orders/<uuid:token>/",
        views.OrderDetailView.as_view(),
        name="order-detail",
    ),
    path(
        "orders/<uuid:token>/pay/",
        views.PayOrderView.as_view(),
        name="order-pay",
    ),
    path(
        "payments/webhook/",
        views.PaymentWebhookView.as_view(),
        name="payment-webhook",
    ),
]
