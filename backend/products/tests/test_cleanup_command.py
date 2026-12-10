from datetime import timedelta

import pytest
from django.core.management import call_command
from django.utils import timezone

from products.models import Cart, Favorite

pytestmark = pytest.mark.django_db


class TestCleanupAnonymousData:
    def test_old_anonymous_rows_are_deleted(self, user1, product1):
        old_cart = Cart.objects.create(session_key="old-session")
        old_favorite = Favorite.objects.create(
            session_key="old-session", product=product1
        )
        new_cart = Cart.objects.create(session_key="new-session")
        new_favorite = Favorite.objects.create(
            session_key="new-session", product=product1
        )
        user_cart, _ = Cart.objects.get_or_create(user=user1)
        user_favorite = Favorite.objects.create(
            user=user1, product=product1
        )
        old_time = timezone.now() - timedelta(days=31)
        Cart.objects.filter(pk__in=[old_cart.pk]).update(created_at=old_time)
        Favorite.objects.filter(pk=old_favorite.pk).update(
            created_at=old_time
        )

        call_command("cleanup_anonymous_data", days=30)

        assert not Cart.objects.filter(pk=old_cart.pk).exists()
        assert not Favorite.objects.filter(pk=old_favorite.pk).exists()
        assert Cart.objects.filter(pk=new_cart.pk).exists()
        assert Favorite.objects.filter(pk=new_favorite.pk).exists()
        assert Cart.objects.filter(pk=user_cart.pk).exists()
        assert Favorite.objects.filter(pk=user_favorite.pk).exists()
