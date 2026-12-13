from django.core.cache import cache
from django.db import transaction
from django.db.models import OuterRef, Subquery
from django.shortcuts import get_object_or_404
from drf_spectacular.utils import extend_schema
from rest_framework import generics, status
from rest_framework.decorators import action
from rest_framework.filters import OrderingFilter, SearchFilter
from rest_framework.pagination import PageNumberPagination
from rest_framework.permissions import (
    AllowAny,
    IsAuthenticatedOrReadOnly,
)
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.viewsets import GenericViewSet, ModelViewSet

from .constants import CATEGORY_CACHE_KEY, CATEGORY_CACHE_TTL
from .models import (
    Brand,
    Cart,
    CartProduct,
    Category,
    Favorite,
    Product,
    Review,
)
from .permissions import IsAdminOrReadOnly, IsAuthorOrReadOnly
from .services import merge_anonymous_cart, merge_anonymous_favorites
from .serializers import (
    AddToCartSerializer,
    BrandSerializer,
    CartProductSerializer,
    CartQuantitySerializer,
    CartSerializer,
    CategorySerializer,
    FavoriteCreateSerializer,
    FavoriteSerializer,
    ProductFilterQuerySerializer,
    ProductSerializer,
    ReviewSerializer,
)


# Brand
@extend_schema(tags=["Бренды"])
class BrandCategoryList(generics.ListAPIView):
    serializer_class = BrandSerializer
    permission_classes = [AllowAny]

    def get_queryset(self):
        return Brand.objects.filter(
            categories__id=self.kwargs["category"]
        ).prefetch_related("categories")


@extend_schema(tags=["Категории"])
class CategoryList(APIView):
    permission_classes = [IsAuthenticatedOrReadOnly]

    def get(self, request):
        data = cache.get(CATEGORY_CACHE_KEY)
        if data is None:
            categories = Category.objects.all()
            serializer = CategorySerializer(categories, many=True)
            data = serializer.data
            cache.set(CATEGORY_CACHE_KEY, data, CATEGORY_CACHE_TTL)
        return Response(data)


# Product
class ProductPagination(PageNumberPagination):
    page_query_param = "page"
    page_size = 10
    page_size_query_param = "page_size"
    max_page_size = 100


@extend_schema(tags=["Товары"])
class ProductList(generics.ListAPIView):
    serializer_class = ProductSerializer
    permission_classes = [AllowAny]

    pagination_class = ProductPagination
    filter_backends = [SearchFilter, OrderingFilter]
    search_fields = ["name", "description"]
    ordering_fields = ["price", "rating"]

    def get_serializer_context(self):
        context = super().get_serializer_context()
        context["request"] = self.request
        return context

    def get_queryset(self):
        queryset = (
            Product.objects.select_related("category", "brand")
            .order_by("id")
        )
        raw_filters = {
            key: value
            for key, value in self.request.query_params.items()
            if value not in ("", None)
        }
        filters = ProductFilterQuerySerializer(data=raw_filters)
        filters.is_valid(raise_exception=True)
        cleaned = filters.validated_data

        category_id = cleaned.get("category_id")
        if category_id:
            queryset = queryset.filter(category_id=category_id)

        price_min = cleaned.get("price_min")
        if price_min is not None:
            queryset = queryset.filter(price__gte=price_min)

        price_max = cleaned.get("price_max")
        if price_max is not None:
            queryset = queryset.filter(price__lte=price_max)

        brand_ids = cleaned.get("brand_ids", [])
        if brand_ids:
            queryset = queryset.filter(brand_id__in=brand_ids)

        if self.request.user.is_authenticated:
            favorite_qs = Favorite.objects.filter(
                user=self.request.user, product=OuterRef("pk")
            ).values("id")[:1]
            cart_product_qs = CartProduct.objects.filter(
                cart__user=self.request.user, product=OuterRef("pk")
            ).values("id")[:1]
        else:
            session_key = self.request.session.session_key
            if session_key:
                favorite_qs = Favorite.objects.filter(
                    session_key=session_key,
                    user__isnull=True,
                    product=OuterRef("pk"),
                ).values("id")[:1]
                cart_product_qs = CartProduct.objects.filter(
                    cart__session_key=session_key,
                    cart__user__isnull=True,
                    product=OuterRef("pk"),
                ).values("id")[:1]
            else:
                favorite_qs = None
                cart_product_qs = None

        if favorite_qs is not None:
            queryset = queryset.annotate(
                annotated_favorite_id=Subquery(favorite_qs),
                annotated_cart_product_id=Subquery(cart_product_qs),
            )

        return queryset


@extend_schema(tags=["Товары"])
class ProductRetrieveUpdateDestroy(generics.RetrieveUpdateDestroyAPIView):
    serializer_class = ProductSerializer
    permission_classes = [IsAdminOrReadOnly]

    def get_queryset(self):
        return Product.objects.all()

    def get_serializer_context(self):
        context = super().get_serializer_context()
        context["request"] = self.request
        return context


# Review
class ReviewPagination(PageNumberPagination):
    page_query_param = "page"
    page_size = 10
    page_size_query_param = "page_size"
    max_page_size = 100


@extend_schema(tags=["Отзывы"])
class ReviewListCreate(generics.ListCreateAPIView):
    serializer_class = ReviewSerializer
    permission_classes = [IsAuthenticatedOrReadOnly]

    pagination_class = ReviewPagination
    filter_backends = [OrderingFilter]
    ordering_fields = ["created_at", "rating"]
    ordering = ["-created_at", "id"]

    def get_product(self):
        return get_object_or_404(
            Product, pk=self.kwargs.get("product_id")
        )

    def get_queryset(self):
        return Review.objects.select_related("author").filter(
            product=self.get_product(),
        )

    def perform_create(self, serializer):
        serializer.save(
            author=self.request.user,
            product=self.get_product(),
        )

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        self.perform_create(serializer)

        return Response(serializer.data, status=status.HTTP_201_CREATED)


@extend_schema(tags=["Отзывы"])
class ReviewRetrieveUpdateDestroy(generics.RetrieveUpdateDestroyAPIView):
    queryset = Review.objects.all()
    serializer_class = ReviewSerializer
    permission_classes = [IsAuthorOrReadOnly]

    def delete(self, request, *args, **kwargs):
        review = self.get_object()
        self.perform_destroy(review)

        return Response(status=status.HTTP_204_NO_CONTENT)


# Favorite
@extend_schema(tags=["Избранные товары"])
class FavoriteViewSet(ModelViewSet):
    permission_classes = [AllowAny]

    def get_queryset(self):
        queryset = Favorite.objects.select_related("product")
        if self.request.user.is_authenticated:
            return queryset.filter(user=self.request.user)

        session_key = self.request.session.session_key
        if session_key:
            return queryset.filter(session_key=session_key, user__isnull=True)

        return Favorite.objects.none()

    def get_serializer_class(self):
        if self.action == "create":
            return FavoriteCreateSerializer
        return FavoriteSerializer

    def _cart_product_ids(self):
        if self.request.user.is_authenticated:
            queryset = CartProduct.objects.filter(
                cart__user=self.request.user
            )
        else:
            session_key = self.request.session.session_key
            if not session_key:
                return {}
            queryset = CartProduct.objects.filter(
                cart__session_key=session_key,
                cart__user__isnull=True,
            )
        return dict(queryset.values_list("product_id", "id"))

    def get_serializer_context(self):
        context = super().get_serializer_context()
        context["cart_product_ids_by_product"] = self._cart_product_ids()
        return context

    def perform_create(self, serializer):
        request = self.request

        if request.user.is_authenticated:
            serializer.save(user=request.user)
        else:
            if not request.session.session_key:
                request.session.create()
            serializer.save(session_key=request.session.session_key)

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        self.perform_create(serializer)

        return Response(serializer.data, status=status.HTTP_201_CREATED)

    def update(self, request, *args, **kwargs):
        return Response(
            {"error": "Метод PUT не разрешён"},
            status=status.HTTP_405_METHOD_NOT_ALLOWED,
        )

    def partial_update(self, request, *args, **kwargs):
        return Response(
            {"error": "Метод PATCH не разрешён"},
            status=status.HTTP_405_METHOD_NOT_ALLOWED,
        )

    @action(detail=False, methods=["delete"], url_path="delete-multiple")
    def delete_multiple(self, request):
        ids_param = request.query_params.get("ids", "")

        if not ids_param:
            return Response(
                {"error": "Не указаны ID для удаления"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            selected_ids = [int(id.strip()) for id in ids_param.split(",")]
        except ValueError:
            return Response(
                {"error": "Некорректный формат ID"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        user_favorites = self.get_queryset().filter(id__in=selected_ids)
        deleted_count, _ = user_favorites.delete()

        if deleted_count == 0:
            return Response(
                {"error": "Избранные товары не найдены"},
                status=status.HTTP_404_NOT_FOUND,
            )

        return Response(
            {"message": f"Товаров удалено: {deleted_count}"},
            status=status.HTTP_200_OK,
        )

    @action(detail=False, methods=["post"], url_path="migrate")
    def migrate_to_user(self, request):
        if not request.user.is_authenticated:
            return Response(
                {"error": "Необходима аутентификация"},
                status=status.HTTP_401_UNAUTHORIZED,
            )

        session_key = request.session.session_key
        if not session_key:
            return Response(
                {"message": "Нет анонимного пользователя для переноса"},
                status=status.HTTP_200_OK,
            )

        with transaction.atomic():
            merged_count = merge_anonymous_favorites(
                request.user, session_key
            )

        if not merged_count:
            return Response(
                {"message": "Нет избранного для переноса"},
                status=status.HTTP_200_OK,
            )

        return Response(
            {"message": "Избранные товары успешно перенесены"},
            status=status.HTTP_200_OK,
        )


# Cart
@extend_schema(tags=["Корзины"])
class CartViewSet(GenericViewSet):
    permission_classes = [AllowAny]
    serializer_class = CartSerializer

    def get_queryset(self):
        base_queryset = Cart.objects.prefetch_related("products__product")
        if self.request.user.is_authenticated:
            return base_queryset.filter(user=self.request.user)

        session_key = self.request.session.session_key
        if session_key:
            return base_queryset.filter(session_key=session_key, user__isnull=True)
        return Cart.objects.none()

    def get_object(self):
        request = self.request
        if not request.user.is_authenticated:
            if not request.session.session_key:
                request.session.create()

        queryset = self.get_queryset()
        if request.user.is_authenticated:
            cart, _ = queryset.get_or_create(user=request.user)
        else:
            cart, _ = queryset.get_or_create(
                session_key=request.session.session_key, user__isnull=True
            )

        return cart

    def _reload_cart(self, cart):
        return self.get_queryset().get(pk=cart.pk)

    def _favorite_ids(self):
        if self.request.user.is_authenticated:
            queryset = Favorite.objects.filter(user=self.request.user)
        else:
            session_key = self.request.session.session_key
            if not session_key:
                return {}
            queryset = Favorite.objects.filter(
                session_key=session_key,
                user__isnull=True,
            )
        return dict(queryset.values_list("product_id", "id"))

    def get_serializer_context(self):
        context = super().get_serializer_context()
        context["favorite_ids_by_product"] = self._favorite_ids()
        return context

    def list(self, request, *args, **kwargs):
        cart = self.get_object()
        serializer = self.get_serializer(cart)
        return Response(serializer.data)

    @action(detail=False, methods=["post"], url_path="add")
    def add_product(self, request):
        cart = self.get_object()
        serializer = AddToCartSerializer(
            data=request.data,
            context={"request": request},
        )

        if serializer.is_valid():
            product = serializer.validated_data.get("product")
            quantity = serializer.validated_data.get("quantity", 1)

            cart_product, created = CartProduct.objects.get_or_create(
                cart=cart,
                product=product,
                defaults={"quantity": quantity},
            )

            if not created:
                cart_product.quantity += quantity
                cart_product.save()

            return Response(
                CartProductSerializer(
                    cart_product,
                    context=self.get_serializer_context(),
                ).data,
                status=status.HTTP_201_CREATED,
            )

        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    @action(detail=False, methods=["patch"], url_path="update/(?P<product_id>\\d+)")
    def update_product(self, request, product_id=None):
        cart = self.get_object()
        cart_product = get_object_or_404(
            CartProduct,
            cart=cart,
            product_id=product_id,
        )

        quantity_serializer = CartQuantitySerializer(data=request.data)
        quantity_serializer.is_valid(raise_exception=True)
        cart_product.quantity = quantity_serializer.validated_data["quantity"]
        cart_product.save(update_fields=["quantity"])

        cart = self._reload_cart(cart)
        cart_serializer = self.get_serializer(cart)
        return Response(cart_serializer.data, status=status.HTTP_200_OK)

    @action(detail=False, methods=["delete"], url_path="remove/(?P<product_id>\\d+)")
    def remove_product(self, request, product_id=None):
        cart = self.get_object()
        cart_product = get_object_or_404(
            CartProduct,
            cart=cart,
            product_id=product_id,
        )
        cart_product.delete()

        cart = self._reload_cart(cart)
        serializer = self.get_serializer(cart)
        return Response(serializer.data, status=status.HTTP_200_OK)

    @action(detail=False, methods=["delete"], url_path="delete-multiple")
    def delete_multiple(self, request):
        cart_product_ids = request.data.get("cart_product_ids", [])
        cart = self.get_object()
        CartProduct.objects.filter(
            cart=cart,
            id__in=cart_product_ids,
        ).delete()

        cart = self._reload_cart(cart)
        serializer = self.get_serializer(cart)
        return Response(serializer.data, status=status.HTTP_200_OK)

    @action(detail=False, methods=["delete"], url_path="clear")
    def clear_cart(self, request):
        cart = self.get_object()
        CartProduct.objects.filter(cart=cart).delete()

        cart = self._reload_cart(cart)
        serializer = self.get_serializer(cart)
        return Response(serializer.data, status=status.HTTP_200_OK)

    @action(detail=False, methods=["post"], url_path="migrate")
    def migrate_to_user(self, request):
        if not request.user.is_authenticated:
            return Response(
                {"error": "Пользователь не авторизован"},
                status=status.HTTP_401_UNAUTHORIZED,
            )

        session_key = request.session.session_key
        if not session_key:
            return Response(
                {"message": "Нет сессии пользователя"},
                status=status.HTTP_200_OK,
            )

        with transaction.atomic():
            user_cart = merge_anonymous_cart(request.user, session_key)

        if user_cart is None:
            return Response(
                {"cart": "Гостевая корзина не существует"},
                status=status.HTTP_200_OK,
            )

        user_cart = self._reload_cart(user_cart)
        serializer = self.get_serializer(user_cart)
        return Response(serializer.data, status=status.HTTP_200_OK)
