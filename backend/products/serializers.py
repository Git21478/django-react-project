from django.core.validators import MaxValueValidator, MinValueValidator
from rest_framework import serializers

from .models import (
    Brand,
    Cart,
    CartProduct,
    Category,
    Favorite,
    Product,
    Review,
)


class BrandSerializer(serializers.ModelSerializer):
    class Meta:
        model = Brand
        fields = ["id", "name", "categories"]


class CategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = Category
        fields = ["id", "name", "slug", "brands"]


class ProductSerializer(serializers.ModelSerializer):
    favorite_id = serializers.SerializerMethodField()
    cart_product_id = serializers.SerializerMethodField()
    is_favorite = serializers.SerializerMethodField()
    is_cart_product = serializers.SerializerMethodField()

    class Meta:
        model = Product
        fields = [
            "id",
            "image",
            "name",
            "description",
            "price",
            "category",
            "brand",
            "slug",
            "rating",
            "review_count",
            "favorite_id",
            "cart_product_id",
            "is_favorite",
            "is_cart_product",
        ]
        read_only_fields = ["rating", "review_count"]

    def validate_price(self, value):
        if value <= 0:
            raise serializers.ValidationError(
                "Цена должна быть больше нуля"
            )
        return value

    def get_favorite_id(self, obj):
        if hasattr(obj, "annotated_favorite_id"):
            return obj.annotated_favorite_id
        favorite_ids = self.context.get("favorite_ids_by_product")
        if favorite_ids is not None:
            return favorite_ids.get(obj.id)
        request = self.context.get("request")
        return obj.get_favorite_id(request) if request else None

    def get_cart_product_id(self, obj):
        if hasattr(obj, "annotated_cart_product_id"):
            return obj.annotated_cart_product_id
        cart_product_ids = self.context.get("cart_product_ids_by_product")
        if cart_product_ids is not None:
            return cart_product_ids.get(obj.id)
        request = self.context.get("request")
        return obj.get_cart_product_id(request) if request else None

    def get_is_favorite(self, obj):
        return self.get_favorite_id(obj) is not None

    def get_is_cart_product(self, obj):
        return self.get_cart_product_id(obj) is not None


class ReviewSerializer(serializers.ModelSerializer):
    rating = serializers.IntegerField(
        validators=[
            MinValueValidator(1, "Рейтинг не может быть меньше 1"),
            MaxValueValidator(5, "Рейтинг не может быть больше 5"),
        ]
    )
    author_id = serializers.IntegerField(source="author.id", read_only=True)
    author = serializers.CharField(source="author.username", read_only=True)

    class Meta:
        model = Review
        fields = [
            "id",
            "title",
            "content",
            "rating",
            "created_at",
            "author_id",
            "author",
            "product_id",
        ]

    def validate(self, attrs):
        request = self.context.get("request")
        view = self.context.get("view")
        product_id = getattr(view, "kwargs", {}).get("product_id")

        if (
            self.instance is None
            and request
            and request.user.is_authenticated
            and product_id
            and Review.objects.filter(
                product_id=product_id, author=request.user
            ).exists()
        ):
            raise serializers.ValidationError(
                {"detail": "Вы уже оставляли отзыв на этот товар"}
            )

        return attrs


# Favorite
class FavoriteSerializer(serializers.ModelSerializer):
    product = ProductSerializer(read_only=True)

    class Meta:
        model = Favorite
        fields = ["id", "product", "created_at"]

    def to_representation(self, instance):
        instance.product.annotated_favorite_id = instance.id
        return super().to_representation(instance)


class FavoriteCreateSerializer(serializers.ModelSerializer):
    product_id = serializers.PrimaryKeyRelatedField(
        queryset=Product.objects.all(), source="product", write_only=True
    )

    class Meta:
        model = Favorite
        fields = ["id", "product", "product_id"]
        read_only_fields = ["product"]

    def to_representation(self, instance):
        return FavoriteSerializer(instance, context=self.context).data

    def validate(self, data):
        request = self.context.get("request")
        if not request:
            raise serializers.ValidationError("Request не найден")

        product = data.get("product")

        if request.user.is_authenticated:
            if Favorite.objects.filter(product=product, user=request.user).exists():
                raise serializers.ValidationError(
                    {"product_id": "Этот товар уже добавлен в избранное"}
                )
            return data

        session_key = request.session.session_key
        if (
            session_key
            and Favorite.objects.filter(
                product=product, session_key=session_key, user__isnull=True
            ).exists()
        ):
            raise serializers.ValidationError(
                {"product_id": "Этот товар уже добавлен в избранное"}
            )

        return data


# Cart
class CartProductSerializer(serializers.ModelSerializer):
    product = ProductSerializer(read_only=True)
    total_price = serializers.ReadOnlyField()

    class Meta:
        model = CartProduct
        fields = ["id", "product", "quantity", "total_price"]

    def to_representation(self, instance):
        instance.product.annotated_cart_product_id = instance.id
        return super().to_representation(instance)


class AddToCartSerializer(serializers.Serializer):
    product_id = serializers.IntegerField(write_only=True, min_value=1)
    quantity = serializers.IntegerField(
        write_only=True,
        min_value=1,
        max_value=32767,
        default=1,
    )

    def validate(self, data):
        request = self.context.get("request")
        if not request:
            raise serializers.ValidationError("Контекст запроса (request) не найден.")

        try:
            product = Product.objects.get(id=data.get("product_id"))
        except Product.DoesNotExist:
            raise serializers.ValidationError({"product_id": "Товар не найден"})

        if request.user.is_authenticated:
            if CartProduct.objects.filter(
                product=product, cart__user=request.user
            ).exists():
                raise serializers.ValidationError(
                    {"product_id": "Этот товар уже есть в корзине"}
                )

        else:
            session_key = request.session.session_key
            if (
                session_key
                and CartProduct.objects.filter(
                    product=product,
                    cart__session_key=session_key,
                    cart__user__isnull=True,
                ).exists()
            ):
                raise serializers.ValidationError(
                    {"product_id": "Этот товар уже есть в корзине"}
                )

        data["product"] = product
        return data


class CartQuantitySerializer(serializers.Serializer):
    quantity = serializers.IntegerField(min_value=1, max_value=32767)


class ProductFilterQuerySerializer(serializers.Serializer):
    category_id = serializers.IntegerField(required=False, min_value=1)
    price_min = serializers.DecimalField(
        required=False, max_digits=10, decimal_places=2, min_value=0
    )
    price_max = serializers.DecimalField(
        required=False, max_digits=10, decimal_places=2, min_value=0
    )
    brand_ids = serializers.CharField(required=False, allow_blank=True)

    def validate_brand_ids(self, value):
        if not value:
            return []
        try:
            brand_ids = [
                int(brand_id)
                for brand_id in value.split(",")
                if brand_id.strip()
            ]
        except ValueError:
            raise serializers.ValidationError(
                "brand_ids должен быть списком числовых ID через запятую"
            )
        if any(brand_id < 1 for brand_id in brand_ids):
            raise serializers.ValidationError(
                "brand_ids должен содержать только положительные ID"
            )
        return brand_ids

    def validate(self, attrs):
        price_min = attrs.get("price_min")
        price_max = attrs.get("price_max")
        if (
            price_min is not None
            and price_max is not None
            and price_min > price_max
        ):
            raise serializers.ValidationError(
                {"price_max": "price_max не может быть меньше price_min"}
            )
        return attrs


class CartSerializer(serializers.ModelSerializer):
    cart_products = CartProductSerializer(source="products", many=True, read_only=True)
    total_quantity = serializers.ReadOnlyField()
    total_price = serializers.ReadOnlyField()

    class Meta:
        model = Cart
        fields = [
            "id",
            "cart_products",
            "total_quantity",
            "total_price",
            "created_at",
            "updated_at",
        ]
