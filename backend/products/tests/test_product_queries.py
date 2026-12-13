import pytest
from django.urls import reverse
from rest_framework import status

pytestmark = pytest.mark.django_db


class TestProductListQueries:
    def test_product_list_does_not_query_per_product(
        self,
        api_auth_client,
        django_assert_max_num_queries,
        product1,
        product2,
    ):
        with django_assert_max_num_queries(5):
            response = api_auth_client.get(reverse("product-list"))

        assert response.status_code == status.HTTP_200_OK
        assert len(response.data["results"]) == 2


class TestFavoriteListQueries:
    def test_favorite_list_does_not_query_per_product(
        self,
        api_auth_client,
        django_assert_num_queries,
        favorite_product11,
        favorite_product12,
    ):
        with django_assert_num_queries(2):
            response = api_auth_client.get(reverse("favorite-list"))

        assert response.status_code == status.HTTP_200_OK
        assert len(response.data) == 2


class TestCartQueries:
    def test_cart_list_does_not_query_per_product(
        self,
        api_auth_client,
        django_assert_num_queries,
        cart_product11,
        cart_product12,
        favorite_product11,
    ):
        with django_assert_num_queries(4):
            response = api_auth_client.get(reverse("cart-list"))

        assert response.status_code == status.HTTP_200_OK
        assert len(response.data["cart_products"]) == 2
