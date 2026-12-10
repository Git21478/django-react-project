import pytest
from django.urls import reverse
from rest_framework import status

from products.models import Brand, Category, Product

pytestmark = pytest.mark.django_db


@pytest.fixture
def filter_products(db):
    category1 = Category.objects.create(name="Category 1", slug="category-1")
    category2 = Category.objects.create(name="Category 2", slug="category-2")
    brand1 = Brand.objects.create(name="Brand 1")
    brand2 = Brand.objects.create(name="Brand 2")
    product1 = Product.objects.create(
        name="Cheap",
        description="cheap product",
        price=100,
        slug="cheap",
        category=category1,
        brand=brand1,
        image="product_images/cheap.jpg",
    )
    product2 = Product.objects.create(
        name="Expensive",
        description="expensive product",
        price=500,
        slug="expensive",
        category=category2,
        brand=brand2,
        image="product_images/expensive.jpg",
    )
    return {
        "category1": category1,
        "category2": category2,
        "brand1": brand1,
        "brand2": brand2,
        "product1": product1,
        "product2": product2,
    }


class TestProductFilters:
    @pytest.mark.parametrize(
        "params",
        [
            {"price_min": "abc"},
            {"price_max": "abc"},
            {"category_id": "abc"},
            {"brand_ids": "a,b"},
            {"brand_ids": "-5,0"},
            {"price_min": "600", "price_max": "100"},
        ],
    )
    def test_invalid_filters_return_400(self, api_client, params):
        response = api_client.get(reverse("product-list"), params)

        assert response.status_code == status.HTTP_400_BAD_REQUEST

    def test_category_filter(self, api_client, filter_products):
        response = api_client.get(
            reverse("product-list"),
            {"category_id": filter_products["category1"].id},
        )

        assert response.status_code == status.HTTP_200_OK
        product_ids = [item["id"] for item in response.data["results"]]
        assert product_ids == [filter_products["product1"].id]

    def test_price_filter(self, api_client, filter_products):
        response = api_client.get(
            reverse("product-list"),
            {"price_min": "200", "price_max": "600"},
        )

        assert response.status_code == status.HTTP_200_OK
        product_ids = [item["id"] for item in response.data["results"]]
        assert product_ids == [filter_products["product2"].id]

    def test_brand_filter(self, api_client, filter_products):
        response = api_client.get(
            reverse("product-list"),
            {
                "brand_ids": (
                    f'{filter_products["brand1"].id},'
                    f'{filter_products["brand2"].id}'
                )
            },
        )

        assert response.status_code == status.HTTP_200_OK
        product_ids = {
            item["id"] for item in response.data["results"]
        }
        assert product_ids == {
            filter_products["product1"].id,
            filter_products["product2"].id,
        }
