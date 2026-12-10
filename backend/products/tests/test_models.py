import pytest
from django.core.exceptions import ValidationError
from django.db import IntegrityError
from django.db.models import ManyToManyField

from products.models import Brand, Category, Favorite, Product

pytestmark = pytest.mark.django_db

class TestBrandModel:
    def test_create_brand(self, brand1):
        assert brand1.pk is not None
        assert brand1.name == "Brand 1"
    
    def test_brand_str_method(self, brand1):
        assert str(brand1) == "Brand 1"
    
    def test_brand_can_be_created_without_categories(self, brand1):
        assert brand1.categories.count() == 0

class TestCategoryModel:
    def test_create_category(self, category1):
        assert category1.pk is not None
        assert category1.name == "Category 1"
        assert category1.slug == "category-1"
    
    def test_category_str_method(self, category1):
        assert str(category1) == "Category 1"
    
    def test_category_slug_unique(self, category1):  
        with pytest.raises(IntegrityError):
            Category.objects.create(name="Category", slug="category-1")
    
    def test_category_brands_relation(self, brand1, brand2, brand3, category1):  
        category1.brands.add(brand1, brand2)
        
        assert category1.brands.count() == 2
        assert brand1 in category1.brands.all()
        assert brand2 in category1.brands.all()
        assert brand3 not in category1.brands.all()
    
    def test_category_brands_blank_true(self, category1):
        assert category1.brands.count() == 0
    
    def test_category_brands_related_name(self):
        field = Category._meta.get_field('brands')
        assert isinstance(field, ManyToManyField)
        assert field.remote_field.related_name == "categories"
        assert field.blank is True
    
    def test_reverse_relation_from_brand_to_categories(self, brand1, category1, category2):
        brand1.categories.add(category1, category2)
        
        assert brand1.categories.count() == 2
        assert category1 in brand1.categories.all()
        assert category2 in brand1.categories.all()

class TestBrandCategoryRelations:
    def test_many_to_many_relationship(self, brand1, brand2, brand3, category1, category2, category3):
        brand1.categories.add(category1, category2)
        brand2.categories.add(category2, category3)
        brand3.categories.add(category1, category3)
        
        assert brand1.categories.count() == 2
        assert brand2.categories.count() == 2
        assert brand3.categories.count() == 2
        
        assert category1.brands.count() == 2
        assert category2.brands.count() == 2
        assert category3.brands.count() == 2
        
        assert brand1 in category1.brands.all()
        assert brand3 in category1.brands.all()
        assert brand2 not in category1.brands.all()
    
    def test_delete_brand_does_not_delete_categories(self, brand1, category1):
        category1.brands.add(brand1)
        category_id = category1.pk
        brand1.delete()
        
        assert Category.objects.filter(pk=category_id).exists()
    
    def test_delete_category_does_not_delete_brands(self, brand1, category1):
        category1.brands.add(brand1)
        brand_id = brand1.pk
        category1.delete()
        
        assert Brand.objects.filter(pk=brand_id).exists()
    
    def test_clear_relationships(self, brand1, brand2, category1):
        category1.brands.add(brand1, brand2)
        assert category1.brands.count() == 2
        
        category1.brands.clear()
        assert category1.brands.count() == 0
        assert brand1.categories.count() == 0
        assert brand2.categories.count() == 0

class TestProduct:
    def test_clean_method_price_validation(self, product1):
        product1.image = "product_images/test.jpg"
        product1.full_clean()

        product3 = Product(
            name="Test Product 3",
            description="description3",
            price=0,
            slug="product-3",
            image="product_images/test.jpg",
        )
        with pytest.raises(ValidationError):
            product3.full_clean()

        product4 = Product(
            name="Test Product 4",
            description="description3",
            price=-1,
            slug="product-4",
            image="product_images/test.jpg",
        )
        with pytest.raises(ValidationError) as exception_info:
            product4.full_clean()

        assert "Price should be a positive number" in str(exception_info.value)

    def test_get_rating_no_reviews(self, product1):
        product1.refresh_from_db()
        assert product1.rating is None

    def test_get_rating_one_review(self, product1, review1):
        product1.refresh_from_db()
        assert float(product1.rating) == 5.0

    def test_get_rating_two_reviews(self, product1, review1, review2):
        product1.refresh_from_db()
        assert float(product1.rating) == 4.5

    def test_get_review_count_no_reviews(self, product1):
        assert product1.review_count == 0

    def test_get_review_count_one_review(self, product1, review1):
        product1.refresh_from_db()
        assert product1.review_count == 1

    def test_get_favorite_id_no_product(self, product1, auth_request):
        assert product1.get_favorite_id(auth_request) is None

    def test_get_favorite_id_product_exists(self, user1, product1, auth_request):
        favorite = Favorite.objects.create(user=user1, product=product1)
        assert product1.get_favorite_id(auth_request) == favorite.id

    def test_get_cart_product_id_no_product(self, product1, auth_request):
        assert product1.get_cart_product_id(auth_request) is None

    def test_get_cart_product_id_product_exists(self, product1, cart_product11, auth_request):
        assert product1.get_cart_product_id(auth_request) == cart_product11.id

    def test_get_is_favorite_false(self, product1, auth_request):
        assert not product1.get_is_favorite(auth_request)

    def test_get_is_favorite_true(self, user1, product2, auth_request):
        Favorite.objects.create(user=user1, product=product2)
        assert product2.get_is_favorite(auth_request)

    def test_get_is_cart_product_false(self, product1, auth_request):
        assert not product1.get_is_cart_product(auth_request)

    def test_get_is_cart_product_true(self, product2, cart_product12, auth_request):
        assert product2.get_is_cart_product(auth_request)

class TestFavoriteModel:
    def test_create_favorite_with_user_and_product(self, user1, product1):
        favorite = Favorite.objects.create(user=user1, product=product1)
        assert favorite.pk is not None
        assert favorite.user == user1
        assert favorite.product == product1
    
    def test_create_favorite_without_user(self, product1):
        favorite = Favorite.objects.create(user=None, product=product1)
        assert favorite.pk is not None
        assert favorite.user is None
        assert favorite.product == product1
    
    def test_create_favorite_without_product(self, user1):
        with pytest.raises(IntegrityError):
            Favorite.objects.create(user=user1, product=None)
    
    def test_same_product_different_users(self, user1, user2, product1):
        fav1 = Favorite.objects.create(user=user1, product=product1)
        fav2 = Favorite.objects.create(user=user2, product=product1)
        
        assert fav1.pk != fav2.pk
        assert Favorite.objects.filter(product=product1).count() == 2
    
    def test_same_user_different_products(self, user1, product1, product2):
        fav1 = Favorite.objects.create(user=user1, product=product1)
        fav2 = Favorite.objects.create(user=user1, product=product2)
        
        assert fav1.pk != fav2.pk
        assert Favorite.objects.filter(user=user1).count() == 2
    
    def test_str_method(self, user1, product1):
        favorite = Favorite.objects.create(user=user1, product=product1)
        expected_str = product1.name
        assert str(favorite) == expected_str
    
    def test_str_method_without_user(self, product1):
        favorite = Favorite.objects.create(user=None, product=product1)
        expected_str = product1.name
        assert str(favorite) == expected_str
    
    def test_verbose_names(self):
        assert Favorite._meta.verbose_name == "Избранный товар"
        assert Favorite._meta.verbose_name_plural == "Избранные товары"
        
        user_field = Favorite._meta.get_field('user')
        assert user_field.verbose_name == "Пользователь"
        assert user_field.blank is True
        assert user_field.null is True
        
        product_field = Favorite._meta.get_field('product')
        assert product_field.verbose_name == "Товар"
        assert product_field.blank is False
        assert product_field.null is False
    
    def test_related_names(self):
        user_field = Favorite._meta.get_field('user')
        assert user_field.remote_field.related_name == "favorites"

        product_field = Favorite._meta.get_field('product')
        assert product_field.remote_field.related_name == "favorites"
    
    def test_cascade_delete_user(self, user1, product1):
        favorite = Favorite.objects.create(user=user1, product=product1)
        fav_id = favorite.pk
        
        user1.delete()
        assert not Favorite.objects.filter(pk=fav_id).exists()
    
    def test_cascade_delete_product(self, user1, product1):
        favorite = Favorite.objects.create(user=user1, product=product1)
        fav_id = favorite.pk
        
        product1.delete()
        assert not Favorite.objects.filter(pk=fav_id).exists()
    
    def test_filter_by_user(self, user1, user2, product1, product2):
        Favorite.objects.create(user=user1, product=product1)
        Favorite.objects.create(user=user1, product=product2)
        Favorite.objects.create(user=user2, product=product1)
        
        user1_favorites = Favorite.objects.filter(user=user1)
        assert user1_favorites.count() == 2
        
        user2_favorites = Favorite.objects.filter(user=user2)
        assert user2_favorites.count() == 1
    
    def test_filter_by_product(self, user1, user2, product1, product2):
        Favorite.objects.create(user=user1, product=product1)
        Favorite.objects.create(user=user1, product=product2)
        Favorite.objects.create(user=user2, product=product1)
        
        product1_favorites = Favorite.objects.filter(product=product1)
        assert product1_favorites.count() == 2
        
        product2_favorites = Favorite.objects.filter(product=product2)
        assert product2_favorites.count() == 1
    
    def test_user_favorites_relation(self, user1, product1, product2):
        fav1 = Favorite.objects.create(user=user1, product=product1)
        fav2 = Favorite.objects.create(user=user1, product=product2)

        assert user1.favorites.count() == 2
        assert fav1 in user1.favorites.all()
        assert fav2 in user1.favorites.all()

    def test_product_favorites_relation(self, user1, user2, product1):
        fav1 = Favorite.objects.create(user=user1, product=product1)
        fav2 = Favorite.objects.create(user=user2, product=product1)

        assert product1.favorites.count() == 2
        assert fav1 in product1.favorites.all()
        assert fav2 in product1.favorites.all()

class TestCartProduct:
    def test_cart_product_total_price(self, cart_product11):
        assert float(cart_product11.total_price) == 1000

    def test_cart_total_quantity(self, cart1, cart_product11, cart_product12):
        assert cart1.total_quantity == 2

    def test_cart_total_price(self, cart1, cart_product11, cart_product12):
        assert float(cart1.total_price) == 3000