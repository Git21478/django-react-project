import pytest

from products.models import CartProduct
from products.serializers import (
    AddToCartSerializer,
    BrandSerializer,
    CartProductSerializer,
    CategorySerializer,
    FavoriteCreateSerializer,
    FavoriteSerializer,
    ProductSerializer,
    ReviewSerializer,
)

pytestmark = pytest.mark.django_db

class TestBrandSerializer:
    def test_brand_serializer_fields(self, brand1):
        serializer = BrandSerializer(brand1)
        
        assert set(serializer.data.keys()) == {"id", "name", "categories"}
        assert serializer.data["id"] == brand1.id
        assert serializer.data["name"] == "Brand 1"
        assert serializer.data["categories"] == []

    def test_brand_serializer_with_categories(self, brand1, category1):
        brand1.categories.add(category1)
        serializer = BrandSerializer(brand1)

        assert serializer.data["categories"] == [category1.id]

    def test_brand_serializer_validation(self):
        serializer = BrandSerializer(data={"name": "Brand", "categories": []})

        assert serializer.is_valid()
        assert serializer.validated_data["name"] == "Brand"

class TestCategorySerializer:
    def test_category_serializer_fields(self, category1):
        serializer = CategorySerializer(category1)
        
        assert set(serializer.data.keys()) == {"id", "name", "slug", "brands"}
        assert serializer.data["id"] == category1.id
        assert serializer.data["name"] == "Category 1"
        assert serializer.data["slug"] == "category-1"
        assert serializer.data["brands"] == []

    def test_category_serializer_with_brands(self, category1, brand1, brand2):
        category1.brands.add(brand1, brand2)
        serializer = CategorySerializer(category1)

        assert set(serializer.data["brands"]) == {brand1.id, brand2.id}

    def test_category_serializer_validation(self):
        data = {"name": "New Category", "slug": "new-category"}
        serializer = CategorySerializer(data=data)
        
        assert serializer.is_valid()
        assert serializer.validated_data["name"] == "New Category"
        assert serializer.validated_data["slug"] == "new-category"

class TestProductSerializer:
    def test_product_serializer_fields(self, product1, auth_request):
        serializer = ProductSerializer(
            product1,
            context={"request": auth_request}
        )

        expected_fields = {
            "id", "image", "name", "description", "price",
            "category", "brand", "slug", "rating", "review_count",
            "favorite_id", "cart_product_id",
            "is_favorite", "is_cart_product"
        }
        assert set(serializer.data.keys()) == expected_fields

        assert serializer.data["id"] == product1.id
        assert serializer.data["name"] == "Product 1"
        assert float(serializer.data["price"]) == 1000.00
        assert serializer.data["rating"] is None
        assert serializer.data["review_count"] == 0
        assert serializer.data["favorite_id"] is None
        assert serializer.data["cart_product_id"] is None
        assert serializer.data["is_favorite"] is False
        assert serializer.data["is_cart_product"] is False

    def test_product_serializer_with_reviews(self, product1, review1, review2, auth_request):
        product1.refresh_from_db()
        serializer = ProductSerializer(
            product1,
            context={"request": auth_request}
        )

        assert float(serializer.data["rating"]) == 4.5
        assert serializer.data["review_count"] == 2

    def test_product_serializer_with_favorite(self, product1, favorite_product11, auth_request):
        serializer = ProductSerializer(
            product1,
            context={"request": auth_request}
        )

        assert serializer.data["favorite_id"] == favorite_product11.id
        assert serializer.data["is_favorite"] is True

    def test_product_serializer_with_cart(self, product1, cart_product11, auth_request):
        serializer = ProductSerializer(
            product1,
            context={"request": auth_request}
        )

        assert serializer.data["cart_product_id"] == cart_product11.id
        assert serializer.data["is_cart_product"] is True

class TestReviewSerializer:
    def test_review_serializer_fields(self, review1, user1):
        serializer = ReviewSerializer(review1)

        expected_fields = {
            "id", "title", "content", "rating", "created_at",
            "author_id", "author", "product_id"
        }
        assert set(serializer.data.keys()) == expected_fields

        assert serializer.data["id"] == review1.id
        assert serializer.data["title"] == "title1"
        assert serializer.data["content"] == "content1"
        assert serializer.data["rating"] == 5
        assert serializer.data["author_id"] == user1.id
        assert serializer.data["author"] == "User1"
        assert serializer.data["product_id"] == review1.product.id

    def test_review_serializer_validation_valid_data(self, product1, user1):
        data = {
            "title": "Test Review",
            "content": "Test Content",
            "rating": 4,
            "product_id": product1.id
        }
        serializer = ReviewSerializer(data=data)

        assert serializer.is_valid()

    def test_review_serializer_validation_rating_too_high(self, product1):
        data = {
            "title": "Test Review",
            "content": "Test Content",
            "rating": 6,
            "product_id": product1.id
        }
        serializer = ReviewSerializer(data=data)

        assert not serializer.is_valid()
        assert "rating" in serializer.errors

    def test_review_serializer_validation_rating_too_low(self, product1):
        data = {
            "title": "Test Review",
            "content": "Test Content",
            "rating": 0,
            "product_id": product1.id
        }
        serializer = ReviewSerializer(data=data)

        assert not serializer.is_valid()
        assert "rating" in serializer.errors

class TestFavoriteSerializer:
    def test_favorite_product_serializer_fields(self, favorite_product11):
        serializer = FavoriteSerializer(favorite_product11)

        assert set(serializer.data.keys()) == {"id", "product", "created_at"}
        assert serializer.data["id"] == favorite_product11.id
        assert serializer.data["product"]["id"] == favorite_product11.product.id

    def test_favorite_product_serializer_nested_product(self, favorite_product11):
        serializer = FavoriteSerializer(favorite_product11)

        product_data = serializer.data["product"]
        assert "id" in product_data
        assert "name" in product_data
        assert "price" in product_data
        assert product_data["name"] == "Product 1"

class TestFavoriteCreateSerializer:
    def test_favorite_create_serializer_fields(self):
        serializer = FavoriteCreateSerializer()

        assert set(serializer.fields.keys()) == {"id", "product", "product_id"}

    def test_favorite_create_serializer_valid_data(self, product1, auth_request):
        data = {"product_id": product1.id}
        serializer = FavoriteCreateSerializer(
            data=data,
            context={"request": auth_request}
        )

        assert serializer.is_valid()
        assert serializer.validated_data["product"] == product1

    def test_favorite_create_serializer_duplicate_product(self, product1, favorite_product11, auth_request):
        data = {"product_id": product1.id}
        serializer = FavoriteCreateSerializer(
            data=data,
            context={"request": auth_request}
        )

        assert not serializer.is_valid()
        assert "product_id" in serializer.errors
        assert "уже добавлен в избранное" in str(serializer.errors["product_id"])

    def test_favorite_create_serializer_without_auth(self, product1, anonymous_request):
        data = {"product_id": product1.id}
        serializer = FavoriteCreateSerializer(
            data=data,
            context={"request": anonymous_request}
        )

        assert serializer.is_valid()

class TestCartProductSerializer:
    def test_cart_product_serializer_fields(self, cart_product11, auth_request):
        serializer = CartProductSerializer(
            cart_product11,
            context={"request": auth_request}
        )

        expected_fields = {"id", "product", "quantity", "total_price"}
        assert set(serializer.data.keys()) == expected_fields

        assert serializer.data["id"] == cart_product11.id
        assert serializer.data["quantity"] == 1

    def test_cart_product_serializer_total_price(self, cart_product11, auth_request):
        serializer = CartProductSerializer(
            cart_product11,
            context={"request": auth_request}
        )

        assert float(serializer.data["total_price"]) == 1000

    def test_cart_product_serializer_nested_product(self, cart_product11, auth_request):
        serializer = CartProductSerializer(
            cart_product11,
            context={"request": auth_request}
        )

        product_data = serializer.data["product"]
        assert "id" in product_data
        assert "name" in product_data
        assert "price" in product_data
        assert product_data["name"] == "Product 1"

class TestAddToCartSerializer:
    def test_add_to_cart_serializer_fields(self):
        serializer = AddToCartSerializer()

        assert set(serializer.fields.keys()) == {"product_id", "quantity"}

    def test_add_to_cart_serializer_valid_data(self, product1, auth_request):
        data = {"product_id": product1.id, "quantity": 3}
        serializer = AddToCartSerializer(
            data=data,
            context={"request": auth_request}
        )

        assert serializer.is_valid()
        assert serializer.validated_data["product"] == product1
        assert serializer.validated_data["quantity"] == 3

    def test_add_to_cart_serializer_default_quantity(self, product1, auth_request):
        data = {"product_id": product1.id}
        serializer = AddToCartSerializer(
            data=data,
            context={"request": auth_request}
        )

        assert serializer.is_valid()
        assert serializer.validated_data["quantity"] == 1

    def test_add_to_cart_serializer_duplicate_product(self, product1, cart_product11, auth_request):
        data = {"product_id": product1.id, "quantity": 2}
        serializer = AddToCartSerializer(
            data=data,
            context={"request": auth_request}
        )

        assert not serializer.is_valid()
        assert "product_id" in serializer.errors
        assert "уже есть в корзине" in str(serializer.errors["product_id"])

    def test_add_to_cart_serializer_nonexistent_product(self, auth_request):
        data = {"product_id": 999}
        serializer = AddToCartSerializer(
            data=data,
            context={"request": auth_request}
        )

        assert not serializer.is_valid()
        assert "product_id" in serializer.errors
        assert "Товар не найден" in str(serializer.errors["product_id"])

    def test_add_to_cart_serializer_without_auth(self, product1, anonymous_request):
        data = {"product_id": product1.id, "quantity": 2}
        serializer = AddToCartSerializer(
            data=data,
            context={"request": anonymous_request}
        )

        assert serializer.is_valid()