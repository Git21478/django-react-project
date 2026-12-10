import pytest
from django.urls import reverse
from rest_framework import status

from products.models import Product
from users.models import User

pytestmark = pytest.mark.django_db


@pytest.fixture
def admin_client(api_client):
    admin = User.objects.create_user(
        username="Admin",
        email="admin@mail.ru",
        password="adminpassword123",
        is_staff=True,
    )
    api_client.force_authenticate(user=admin)
    return api_client


class TestProductPermissions:
    def test_anonymous_can_read_product(self, api_client, product1):
        url = reverse(
            "product-retrieve-change-delete", kwargs={"pk": product1.pk}
        )

        response = api_client.get(url)

        assert response.status_code == status.HTTP_200_OK

    def test_regular_user_cannot_update_product(
        self, api_auth_client, product1
    ):
        url = reverse(
            "product-retrieve-change-delete", kwargs={"pk": product1.pk}
        )

        response = api_auth_client.patch(
            url, {"price": "1.00"}, format="json"
        )

        assert response.status_code == status.HTTP_403_FORBIDDEN
        product1.refresh_from_db()
        assert float(product1.price) == 1000.0

    def test_regular_user_cannot_delete_product(
        self, api_auth_client, product1
    ):
        url = reverse(
            "product-retrieve-change-delete", kwargs={"pk": product1.pk}
        )

        response = api_auth_client.delete(url)

        assert response.status_code == status.HTTP_403_FORBIDDEN
        assert Product.objects.filter(pk=product1.pk).exists()

    def test_admin_can_update_product(self, admin_client, product1):
        url = reverse(
            "product-retrieve-change-delete", kwargs={"pk": product1.pk}
        )

        response = admin_client.patch(
            url, {"price": "1500.00"}, format="json"
        )

        assert response.status_code == status.HTTP_200_OK
        product1.refresh_from_db()
        assert float(product1.price) == 1500.0

    def test_admin_cannot_set_non_positive_price(
        self, admin_client, product1
    ):
        url = reverse(
            "product-retrieve-change-delete", kwargs={"pk": product1.pk}
        )

        response = admin_client.patch(
            url, {"price": "0.00"}, format="json"
        )

        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert "price" in response.data

    def test_rating_and_review_count_are_read_only(
        self, admin_client, product1
    ):
        url = reverse(
            "product-retrieve-change-delete", kwargs={"pk": product1.pk}
        )

        response = admin_client.patch(
            url,
            {"rating": "5.0", "review_count": 99},
            format="json",
        )

        assert response.status_code == status.HTTP_200_OK
        product1.refresh_from_db()
        assert product1.rating is None
        assert product1.review_count == 0
