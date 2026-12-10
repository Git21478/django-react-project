from datetime import timedelta

from django.core.management.base import BaseCommand
from django.utils import timezone

from products.models import Cart, Favorite


class Command(BaseCommand):
    help = "Delete stale anonymous carts and favorites."

    def add_arguments(self, parser):
        parser.add_argument(
            "--days",
            type=int,
            default=30,
            help="Delete anonymous rows older than this many days.",
        )

    def handle(self, *args, **options):
        cutoff = timezone.now() - timedelta(days=options["days"])

        carts, _ = Cart.objects.filter(
            user__isnull=True,
            created_at__lt=cutoff,
        ).delete()
        favorites, _ = Favorite.objects.filter(
            user__isnull=True,
            created_at__lt=cutoff,
        ).delete()

        self.stdout.write(
            self.style.SUCCESS(
                f"Deleted {carts} cart-related and {favorites} favorite rows "
                f"older than {options['days']} days."
            )
        )
