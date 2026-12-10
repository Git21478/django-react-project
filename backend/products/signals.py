from django.core.cache import cache
from django.db.models import Avg, Count
from django.db.models.signals import (
    m2m_changed,
    post_delete,
    post_save,
    pre_save,
)
from django.dispatch import receiver

from users.models import User

from .constants import CATEGORY_CACHE_KEY
from .models import Cart, Category, Product, Review


@receiver(post_save, sender=User)
def create_cart(sender, instance, created, **kwargs):
    if created:
        Cart.objects.create(user=instance)


@receiver(pre_save, sender=Product)
def remember_product_taxonomy(sender, instance, **kwargs):
    if not instance.pk:
        return

    old_values = (
        Product.objects.filter(pk=instance.pk)
        .values("category_id", "brand_id")
        .first()
    )
    if old_values:
        instance._old_category_id = old_values["category_id"]
        instance._old_brand_id = old_values["brand_id"]


@receiver(post_save, sender=Product)
def update_category_brands(sender, instance, created, **kwargs):
    old_category_id = getattr(instance, "_old_category_id", None)
    old_brand_id = getattr(instance, "_old_brand_id", None)

    if old_category_id and old_brand_id and (
        old_category_id != instance.category_id
        or old_brand_id != instance.brand_id
    ):
        old_category = Category.objects.filter(pk=old_category_id).first()
        still_used = Product.objects.filter(
            category_id=old_category_id, brand_id=old_brand_id
        ).exists()
        if old_category and not still_used:
            old_category.brands.remove(old_brand_id)
            old_category.save()

    if instance.category_id and instance.brand_id:
        category = instance.category
        if not category.brands.filter(pk=instance.brand_id).exists():
            category.brands.add(instance.brand_id)
            category.save()


@receiver(post_delete, sender=Product)
def delete_category_brand(sender, instance, **kwargs):
    if not instance.category_id or not instance.brand_id:
        return

    category = Category.objects.filter(pk=instance.category_id).first()
    if category is None:
        return

    still_used = Product.objects.filter(
        category_id=instance.category_id, brand_id=instance.brand_id
    ).exists()
    if not still_used:
        category.brands.remove(instance.brand_id)
        category.save()


@receiver([post_save, post_delete], sender=Category)
@receiver(m2m_changed, sender=Category.brands.through)
def invalidate_categories_cache(sender, **kwargs):
    cache.delete(CATEGORY_CACHE_KEY)


@receiver([post_save, post_delete], sender=Review)
def update_product_rating_and_count(sender, instance, **kwargs):
    stats = Review.objects.filter(product_id=instance.product_id).aggregate(
        avg_rating=Avg("rating"), review_count=Count("id")
    )
    updated_data = {"review_count": stats["review_count"]}

    if stats["avg_rating"] is not None:
        updated_data["rating"] = round(stats["avg_rating"], 1)
    else:
        updated_data["rating"] = None

    Product.objects.filter(id=instance.product_id).update(**updated_data)
