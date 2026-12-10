import pytest
from django.urls import reverse
from rest_framework import status

from products.models import Cart, CartProduct, Favorite

pytestmark = pytest.mark.django_db


def add_anonymous_cart_product(api_client, product, quantity=None):
    response = api_client.post(
        reverse("cart-add-product"),
        {"product_id": product.id},
        format="json",
    )
    assert response.status_code == status.HTTP_201_CREATED

    if quantity is not None:
        response = api_client.patch(
            reverse("cart-update-product", kwargs={"product_id": product.id}),
            {"quantity": quantity},
            format="json",
        )
        assert response.status_code == status.HTTP_200_OK


def add_anonymous_favorite(api_client, product):
    response = api_client.post(
        reverse("favorite-list"),
        {"product_id": product.id},
        format="json",
    )
    assert response.status_code == status.HTTP_201_CREATED


def login(api_client, user, password="testpassword123"):
    return api_client.post(
        reverse("login"),
        {"email": user.email, "password": password},
        format="json",
    )


class TestLoginMerge:
    def test_anonymous_cart_and_favorites_are_merged(
        self, api_client, user1, product1
    ):
        add_anonymous_cart_product(api_client, product1)
        add_anonymous_favorite(api_client, product1)
        old_session_key = Cart.objects.get(user__isnull=True).session_key

        response = login(api_client, user1)

        assert response.status_code == status.HTTP_200_OK
        assert api_client.session.session_key != old_session_key
        assert CartProduct.objects.filter(
            cart__user=user1, product=product1
        ).exists()
        assert not Cart.objects.filter(session_key=old_session_key).exists()
        assert Favorite.objects.filter(
            user=user1, product=product1
        ).exists()
        assert not Favorite.objects.filter(
            session_key=old_session_key
        ).exists()

    def test_multiple_anonymous_products_are_moved(
        self, api_client, user1, product1, product2
    ):
        add_anonymous_cart_product(api_client, product1)
        add_anonymous_cart_product(api_client, product2)
        old_session_key = Cart.objects.get(user__isnull=True).session_key

        response = login(api_client, user1)

        assert response.status_code == status.HTTP_200_OK
        moved_products = set(
            CartProduct.objects.filter(cart__user=user1).values_list(
                "product_id", flat=True
            )
        )
        assert moved_products == {product1.id, product2.id}
        assert not Cart.objects.filter(session_key=old_session_key).exists()

    def test_duplicate_cart_product_quantities_are_summed(
        self, api_client, user1, product1
    ):
        user_cart, _ = Cart.objects.get_or_create(user=user1)
        CartProduct.objects.create(
            cart=user_cart, product=product1, quantity=3
        )
        add_anonymous_cart_product(api_client, product1, quantity=2)

        response = login(api_client, user1)

        assert response.status_code == status.HTTP_200_OK
        cart_product = CartProduct.objects.get(
            cart__user=user1, product=product1
        )
        assert cart_product.quantity == 5
        assert CartProduct.objects.filter(
            cart__user=user1, product=product1
        ).count() == 1

    def test_cart_quantity_is_capped_on_merge(
        self, api_client, user1, product1
    ):
        user_cart, _ = Cart.objects.get_or_create(user=user1)
        CartProduct.objects.create(
            cart=user_cart,
            product=product1,
            quantity=32767,
        )
        add_anonymous_cart_product(api_client, product1)

        response = login(api_client, user1)

        assert response.status_code == status.HTTP_200_OK
        cart_product = CartProduct.objects.get(
            cart__user=user1, product=product1
        )
        assert cart_product.quantity == 32767

    def test_duplicate_favorite_is_removed(
        self, api_client, user1, product1
    ):
        Favorite.objects.create(user=user1, product=product1)
        add_anonymous_favorite(api_client, product1)

        response = login(api_client, user1)

        assert response.status_code == status.HTTP_200_OK
        assert Favorite.objects.filter(
            user=user1, product=product1
        ).count() == 1
        assert not Favorite.objects.filter(user__isnull=True).exists()

    def test_failed_login_keeps_anonymous_data(
        self, api_client, user1, product1
    ):
        add_anonymous_cart_product(api_client, product1)
        old_session_key = Cart.objects.get(user__isnull=True).session_key

        response = login(api_client, user1, password="wrong-password")

        assert response.status_code == status.HTTP_401_UNAUTHORIZED
        assert Cart.objects.filter(session_key=old_session_key).exists()
        assert not CartProduct.objects.filter(
            cart__user=user1, product=product1
        ).exists()

    def test_other_sessions_are_not_merged(
        self, api_client, user1, product1, product2
    ):
        other_cart = Cart.objects.create(session_key="other-session")
        CartProduct.objects.create(cart=other_cart, product=product2)
        Favorite.objects.create(
            session_key="other-session", product=product2
        )
        add_anonymous_cart_product(api_client, product1)

        response = login(api_client, user1)

        assert response.status_code == status.HTTP_200_OK
        assert CartProduct.objects.filter(
            cart__session_key="other-session", product=product2
        ).exists()
        assert Favorite.objects.filter(
            session_key="other-session", product=product2
        ).exists()

    def test_login_without_anonymous_data(self, api_client, user1):
        response = login(api_client, user1)

        assert response.status_code == status.HTTP_200_OK
        assert api_client.session.session_key is not None
