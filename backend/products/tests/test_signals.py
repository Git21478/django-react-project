import pytest
from django.core.cache import cache

from products.constants import CATEGORY_CACHE_KEY
from products.models import Category, Product

pytestmark = pytest.mark.django_db


def make_product(**kwargs):
    defaults = {
        "name": "Signal product",
        "description": "description",
        "price": 100,
        "slug": "signal-product",
        "image": "product_images/signal.jpg",
    }
    defaults.update(kwargs)
    return Product.objects.create(**defaults)


class TestProductTaxonomySignals:
    def test_brand_is_added_to_category(self, category1, brand1):
        make_product(category=category1, brand=brand1)

        assert category1.brands.filter(pk=brand1.pk).exists()

    def test_changed_brand_updates_old_and_new_category(
        self, category1, brand1, brand2
    ):
        product = make_product(category=category1, brand=brand1)

        product.brand = brand2
        product.save()

        assert not category1.brands.filter(pk=brand1.pk).exists()
        assert category1.brands.filter(pk=brand2.pk).exists()

    def test_changed_category_updates_both_categories(
        self, category1, category2, brand1
    ):
        product = make_product(category=category1, brand=brand1)

        product.category = category2
        product.save()

        assert not category1.brands.filter(pk=brand1.pk).exists()
        assert category2.brands.filter(pk=brand1.pk).exists()

    def test_brand_is_kept_while_another_product_uses_it(
        self, category1, brand1, brand2
    ):
        first = make_product(category=category1, brand=brand1)
        make_product(
            category=category1,
            brand=brand1,
            slug="second-signal-product",
        )

        first.brand = brand2
        first.save()

        assert category1.brands.filter(pk=brand1.pk).exists()
        assert category1.brands.filter(pk=brand2.pk).exists()


class TestCategoryCacheSignals:
    def test_category_save_invalidates_cache(self, category1):
        cache.set(CATEGORY_CACHE_KEY, "cached")

        category1.name = "Updated"
        category1.save()

        assert cache.get(CATEGORY_CACHE_KEY) is None

    def test_category_brands_change_invalidates_cache(
        self, category1, brand1
    ):
        cache.set(CATEGORY_CACHE_KEY, "cached")

        category1.brands.add(brand1)

        assert cache.get(CATEGORY_CACHE_KEY) is None
