import pytest
from django.urls import reverse
from rest_framework import status

from products.models import Cart, CartProduct, Favorite

pytestmark = pytest.mark.django_db


class TestCartEndpoints:
    def test_cart_root_rejects_create(self, api_auth_client, product1):
        response = api_auth_client.post(
            reverse("cart-list"),
            {"product_id": product1.id},
            format="json",
        )

        assert response.status_code == status.HTTP_405_METHOD_NOT_ALLOWED

    def test_cart_root_rejects_update_and_delete(self, api_auth_client):
        url = reverse("cart-list")

        assert api_auth_client.patch(url, {}, format="json").status_code == (
            status.HTTP_405_METHOD_NOT_ALLOWED
        )
        assert api_auth_client.delete(url).status_code == (
            status.HTTP_405_METHOD_NOT_ALLOWED
        )

    def test_get_current_cart(self, api_auth_client, user1, product1):
        cart, _ = Cart.objects.get_or_create(user=user1)
        CartProduct.objects.create(cart=cart, product=product1, quantity=2)

        response = api_auth_client.get(reverse("cart-list"))

        assert response.status_code == status.HTTP_200_OK
        assert response.data["total_quantity"] == 2
        assert response.data["cart_products"][0]["product"]["id"] == product1.id

    def test_cart_custom_actions_still_available(
        self, api_auth_client, user1, product1
    ):
        cart, _ = Cart.objects.get_or_create(user=user1)
        cart_product = CartProduct.objects.create(
            cart=cart, product=product1, quantity=1
        )

        response = api_auth_client.patch(
            reverse("cart-update-product", kwargs={"product_id": product1.id}),
            {"quantity": 3},
            format="json",
        )
        assert response.status_code == status.HTTP_200_OK
        cart_product.refresh_from_db()
        assert cart_product.quantity == 3

        response = api_auth_client.delete(
            reverse("cart-remove-product", kwargs={"product_id": product1.id})
        )
        assert response.status_code == status.HTTP_200_OK
        assert not CartProduct.objects.filter(pk=cart_product.pk).exists()

    def test_add_product_to_cart(self, api_auth_client, user1, product1):
        response = api_auth_client.post(
            reverse("cart-add-product"),
            {"product_id": product1.id, "quantity": 1},
            format="json",
        )

        assert response.status_code == status.HTTP_201_CREATED
        cart_product = CartProduct.objects.get(cart__user=user1, product=product1)
        assert response.data["id"] == cart_product.id
        assert response.data["quantity"] == 1

    @pytest.mark.parametrize("quantity", ["abc", 0, 32768])
    def test_update_quantity_rejects_invalid_values(
        self, api_auth_client, user1, product1, quantity
    ):
        cart, _ = Cart.objects.get_or_create(user=user1)
        cart_product = CartProduct.objects.create(
            cart=cart, product=product1, quantity=1
        )

        response = api_auth_client.patch(
            reverse(
                "cart-update-product",
                kwargs={"product_id": product1.id},
            ),
            {"quantity": quantity},
            format="json",
        )

        assert response.status_code == status.HTTP_400_BAD_REQUEST
        cart_product.refresh_from_db()
        assert cart_product.quantity == 1

    def test_add_quantity_too_large_is_rejected(
        self, api_auth_client, user1, product1
    ):
        response = api_auth_client.post(
            reverse("cart-add-product"),
            {"product_id": product1.id, "quantity": 40000},
            format="json",
        )

        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert not CartProduct.objects.filter(
            cart__user=user1, product=product1
        ).exists()

    def test_add_product_requires_product_id(self, api_auth_client, product1):
        response = api_auth_client.post(
            reverse("cart-add-product"),
            {"product": product1.id},
            format="json",
        )

        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert "product_id" in response.data

    def test_clear_cart(self, api_auth_client, user1, product1):
        cart, _ = Cart.objects.get_or_create(user=user1)
        CartProduct.objects.create(cart=cart, product=product1)

        response = api_auth_client.delete(reverse("cart-clear-cart"))

        assert response.status_code == status.HTTP_200_OK
        assert not CartProduct.objects.filter(cart__user=user1).exists()

    def test_delete_multiple_cart_products(
        self, api_auth_client, user1, product1, product2
    ):
        cart, _ = Cart.objects.get_or_create(user=user1)
        first = CartProduct.objects.create(cart=cart, product=product1)
        second = CartProduct.objects.create(cart=cart, product=product2)

        response = api_auth_client.delete(
            reverse("cart-delete-multiple"),
            {"cart_product_ids": [first.id, second.id]},
            format="json",
        )

        assert response.status_code == status.HTTP_200_OK
        assert not CartProduct.objects.filter(cart__user=user1).exists()

    def test_migrate_cart_requires_auth(self, api_client):
        response = api_client.post(reverse("cart-migrate-to-user"))

        assert response.status_code == status.HTTP_401_UNAUTHORIZED

    def test_migrate_cart_without_anonymous_cart(self, api_auth_client):
        response = api_auth_client.post(reverse("cart-migrate-to-user"))

        assert response.status_code == status.HTTP_200_OK

    def test_add_product_anonymous(self, api_client, product1):
        response = api_client.post(
            reverse("cart-add-product"),
            {"product_id": product1.id},
            format="json",
        )

        assert response.status_code == status.HTTP_201_CREATED
        assert Cart.objects.filter(
            user__isnull=True, session_key__isnull=False
        ).exists()


class TestFavoriteEndpoints:
    def test_add_favorite_with_product_id(self, api_auth_client, user1, product1):
        response = api_auth_client.post(
            reverse("favorite-list"),
            {"product_id": product1.id},
            format="json",
        )

        assert response.status_code == status.HTTP_201_CREATED
        favorite = Favorite.objects.get(user=user1, product=product1)
        assert response.data["id"] == favorite.id

    def test_add_favorite_requires_product_id(self, api_auth_client, product1):
        response = api_auth_client.post(
            reverse("favorite-list"),
            {"product": product1.id},
            format="json",
        )

        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert "product_id" in response.data

    def test_duplicate_favorite_returns_product_id_error(
        self, api_auth_client, user1, product1
    ):
        Favorite.objects.create(user=user1, product=product1)

        response = api_auth_client.post(
            reverse("favorite-list"),
            {"product_id": product1.id},
            format="json",
        )

        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert "product_id" in response.data
