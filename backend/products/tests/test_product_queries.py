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
