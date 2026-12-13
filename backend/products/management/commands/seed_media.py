from django.conf import settings
from django.core.files.base import ContentFile, File
from django.core.files.storage import default_storage
from django.core.management.base import BaseCommand, CommandError

MEDIA_SOURCE = settings.BASE_DIR / "media_dumps/media_for_quickstart"
MEDIA_SEED_MARKER = ".seed_media_complete"


class Command(BaseCommand):
    help = "Upload quickstart media files once, when the database dump is loaded."

    def handle(self, *args, **options):
        if default_storage.exists(MEDIA_SEED_MARKER):
            self.stdout.write(
                self.style.SUCCESS("Media already seeded, skipping.")
            )
            return

        if not MEDIA_SOURCE.is_dir():
            raise CommandError(
                f"Media directory not found: {MEDIA_SOURCE}"
            )

        uploaded = 0
        for file_path in sorted(MEDIA_SOURCE.rglob("*")):
            if file_path.is_symlink() or not file_path.is_file():
                continue

            relative_name = file_path.relative_to(
                MEDIA_SOURCE
            ).as_posix()

            if default_storage.exists(relative_name):
                default_storage.delete(relative_name)

            with file_path.open("rb") as media_file:
                default_storage.save(relative_name, File(media_file))

            uploaded += 1

        if uploaded == 0:
            raise CommandError(
                f"No media files found under {MEDIA_SOURCE}"
            )

        default_storage.save(MEDIA_SEED_MARKER, ContentFile(b""))

        self.stdout.write(
            self.style.SUCCESS(f"Media seed complete: uploaded={uploaded}")
        )
