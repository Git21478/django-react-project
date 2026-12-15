from decimal import Decimal

import pytest
from django.urls import reverse
from rest_framework import status

from orders.models import Order, OrderStatusEvent
from products.models import CartProduct

pytestmark = pytest.mark.django_db


def add_to_cart(client, product, quantity=1):
    return client.post(
        reverse("cart-add-product"),
        {"product_id": product.id, "quantity": quantity},
        format="json",
    )


class TestGuestCheckout:
    def test_guest_creates_order_and_gets_token(self, api_client, product1):
        assert add_to_cart(api_client, product1).status_code == status.HTTP_201_CREATED

        response = api_client.post(reverse("order-list"), {}, format="json")

        assert response.status_code == status.HTTP_201_CREATED
        order = Order.objects.get()
        assert order.user is None
        assert order.session_key is not None
        assert order.status == Order.Status.CREATED
        assert order.total_amount == Decimal("1000.00")
        assert order.items.count() == 1
        item = order.items.get()
        assert item.product_name == product1.name
        assert item.product_price == product1.price
        assert response.data["access_token"] == str(order.access_token)
        assert response.data["order_url"] == f"/orders/{order.access_token}"
        assert not CartProduct.objects.exists()
        assert OrderStatusEvent.objects.filter(order=order, to_status="created").exists()

    def test_guest_can_view_order_by_token(self, api_client, product1):
        add_to_cart(api_client, product1)
        created = api_client.post(reverse("order-list"), {}, format="json")
        token = created.data["access_token"]

        response = api_client.get(reverse("order-detail", kwargs={"token": token}))

        assert response.status_code == status.HTTP_200_OK
        assert response.data["status"] == Order.Status.CREATED
        assert response["Cache-Control"] == "no-store"

    def test_unknown_token_returns_404(self, api_client):
        response = api_client.get(
            reverse(
                "order-detail",
                kwargs={"token": "00000000-0000-0000-0000-000000000000"},
            )
        )
        assert response.status_code == status.HTTP_404_NOT_FOUND

    def test_empty_cart_returns_400(self, api_client):
        response = api_client.post(reverse("order-list"), {}, format="json")
        assert response.status_code == status.HTTP_400_BAD_REQUEST

    def test_order_snapshot_survives_price_change(self, api_client, product1):
        add_to_cart(api_client, product1)
        created = api_client.post(reverse("order-list"), {}, format="json")
        order = Order.objects.get()
        product1.price = Decimal("2500.00")
        product1.save()

        token = created.data["access_token"]
        response = api_client.get(reverse("order-detail", kwargs={"token": token}))
        assert response.data["total_amount"] == "1000.00"
        assert response.data["items"][0]["product_price"] == "1000.00"
        order.refresh_from_db()
        assert order.total_amount == Decimal("1000.00")

    def test_anonymous_order_list_forbidden(self, api_client):
        response = api_client.get(reverse("order-list"))
        assert response.status_code == status.HTTP_403_FORBIDDEN

    def test_invalid_display_currency_returns_400(self, api_client, product1):
        add_to_cart(api_client, product1)
        response = api_client.post(
            reverse("order-list"),
            {"display_currency": "GBP"},
            format="json",
        )
        assert response.status_code == status.HTTP_400_BAD_REQUEST


class TestAuthenticatedCheckout:
    def test_authenticated_order_links_to_user(self, api_auth_client, user1, product1):
        assert add_to_cart(api_auth_client, product1).status_code == status.HTTP_201_CREATED

        response = api_auth_client.post(reverse("order-list"), {}, format="json")

        assert response.status_code == status.HTTP_201_CREATED
        order = Order.objects.get()
        assert order.user == user1
        assert order.session_key is None

    def test_user_sees_only_own_orders(self, api_auth_client, user1, product1, product2):
        add_to_cart(api_auth_client, product1)
        api_auth_client.post(reverse("order-list"), {}, format="json")
        Order.objects.create(user=user1, total_amount=Decimal("100.00"))

        response = api_auth_client.get(reverse("order-list"))
        assert response.status_code == status.HTTP_200_OK
        assert len(response.data) == 2
