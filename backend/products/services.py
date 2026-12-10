from django.db import transaction

from .models import Cart, CartProduct, Favorite

MAX_CART_PRODUCT_QUANTITY = 32767


def _lock_user(user):
    user.__class__.objects.select_for_update().get(pk=user.pk)


@transaction.atomic
def merge_anonymous_cart(user, session_key):
    """Move an anonymous cart into the user's cart.

    Returns the user's cart when an anonymous cart existed, otherwise None.
    Anonymous cart and user rows are locked to make concurrent logins safe.
    """
    if not session_key:
        return None

    anonymous_cart = (
        Cart.objects.select_for_update()
        .filter(session_key=session_key, user__isnull=True)
        .first()
    )
    if anonymous_cart is None:
        return None

    _lock_user(user)
    user_cart, _ = Cart.objects.get_or_create(user=user)
    user_cart = Cart.objects.select_for_update().get(pk=user_cart.pk)

    anonymous_products = list(
        CartProduct.objects.select_for_update()
        .filter(cart=anonymous_cart)
        .select_related("product")
    )
    for anonymous_product in anonymous_products:
        user_product = CartProduct.objects.filter(
            cart=user_cart, product=anonymous_product.product
        ).first()
        if user_product:
            user_product.quantity = min(
                user_product.quantity + anonymous_product.quantity,
                MAX_CART_PRODUCT_QUANTITY,
            )
            user_product.save(update_fields=["quantity"])
            anonymous_product.delete()
        else:
            anonymous_product.cart = user_cart
            anonymous_product.save(update_fields=["cart"])

    anonymous_cart.delete()
    return user_cart


@transaction.atomic
def merge_anonymous_favorites(user, session_key):
    """Move anonymous favorites into the user's favorites.

    Duplicate favorites are removed. Returns the number of moved rows.
    """
    if not session_key:
        return 0

    anonymous_favorites = list(
        Favorite.objects.select_for_update().filter(
            session_key=session_key, user__isnull=True
        )
    )
    if not anonymous_favorites:
        return 0

    _lock_user(user)
    merged_count = 0
    for favorite in anonymous_favorites:
        existing = Favorite.objects.filter(
            user=user, product_id=favorite.product_id
        ).exists()
        if existing:
            favorite.delete()
        else:
            favorite.user = user
            favorite.session_key = None
            favorite.save(update_fields=["user", "session_key"])
            merged_count += 1

    return merged_count


def merge_anonymous_data(user, session_key):
    """Merge the anonymous cart and favorites for a session into a user."""
    if not session_key:
        return

    with transaction.atomic():
        merge_anonymous_cart(user, session_key)
        merge_anonymous_favorites(user, session_key)
