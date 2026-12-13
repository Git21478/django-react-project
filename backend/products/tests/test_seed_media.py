from io import StringIO

import pytest
from django.conf import settings
from django.core.files.base import ContentFile
from django.core.files.storage import FileSystemStorage
from django.core.management import call_command
from django.core.management.base import CommandError

from products.management.commands import seed_media as seed_media_module

pytestmark = pytest.mark.django_db


@pytest.fixture
def media_storage(tmp_path, monkeypatch):
    storage = FileSystemStorage(location=str(tmp_path / "storage"))
    monkeypatch.setattr(seed_media_module, "default_storage", storage)
    return storage


@pytest.fixture
def media_source(tmp_path, monkeypatch):
    source = tmp_path / "source"
    product_file = source / "product_images" / "a.webp"
    avatar_file = source / "profile_avatars" / "b.jpg"
    product_file.parent.mkdir(parents=True)
    avatar_file.parent.mkdir(parents=True)
    product_file.write_bytes(b"product-image")
    avatar_file.write_bytes(b"avatar-image")
    monkeypatch.setattr(seed_media_module, "MEDIA_SOURCE", source)
    return source


class TestSeedMediaCommand:
    def test_default_media_source_is_absolute(self):
        assert seed_media_module.MEDIA_SOURCE == (
            settings.BASE_DIR / "media_dumps/media_for_quickstart"
        )

    def test_uploads_all_files_and_creates_marker(
        self, media_storage, media_source
    ):
        output = StringIO()

        call_command("seed_media", stdout=output)

        assert media_storage.exists("product_images/a.webp")
        assert media_storage.exists("profile_avatars/b.jpg")
        assert media_storage.exists(seed_media_module.MEDIA_SEED_MARKER)
        assert "uploaded=2" in output.getvalue()

    def test_marker_skips_repeated_seeding(
        self, media_storage, media_source
    ):
        call_command("seed_media", stdout=StringIO())
        (media_source / "product_images" / "a.webp").write_bytes(b"new")

        output = StringIO()
        call_command("seed_media", stdout=output)

        with media_storage.open("product_images/a.webp", "rb") as stored:
            assert stored.read() == b"product-image"
        assert "already seeded" in output.getvalue()

    def test_first_run_overwrites_existing_files(
        self, media_storage, media_source
    ):
        media_storage.save(
            "product_images/a.webp",
            ContentFile(b"stale"),
        )

        call_command("seed_media", stdout=StringIO())

        with media_storage.open("product_images/a.webp", "rb") as stored:
            assert stored.read() == b"product-image"
        assert media_storage.exists(seed_media_module.MEDIA_SEED_MARKER)

    def test_marker_skips_even_when_source_is_missing(
        self, media_storage, tmp_path, monkeypatch
    ):
        missing_source = tmp_path / "missing"
        monkeypatch.setattr(
            seed_media_module,
            "MEDIA_SOURCE",
            missing_source,
        )
        media_storage.save(
            seed_media_module.MEDIA_SEED_MARKER,
            ContentFile(b""),
        )

        output = StringIO()
        call_command("seed_media", stdout=output)

        assert "already seeded" in output.getvalue()

    def test_failed_upload_does_not_create_marker(
        self, media_storage, media_source, monkeypatch
    ):
        original_save = media_storage.save
        calls = {"count": 0}

        def failing_save(name, content, max_length=None):
            if name == seed_media_module.MEDIA_SEED_MARKER:
                return original_save(name, content, max_length)
            calls["count"] += 1
            if calls["count"] == 2:
                raise OSError("upload failed")
            return original_save(name, content, max_length)

        monkeypatch.setattr(media_storage, "save", failing_save)

        with pytest.raises(OSError):
            call_command("seed_media", stdout=StringIO())

        assert not media_storage.exists(seed_media_module.MEDIA_SEED_MARKER)

    def test_empty_source_raises(
        self, media_storage, tmp_path, monkeypatch
    ):
        empty_source = tmp_path / "empty"
        empty_source.mkdir()
        monkeypatch.setattr(
            seed_media_module,
            "MEDIA_SOURCE",
            empty_source,
        )

        with pytest.raises(CommandError):
            call_command("seed_media", stdout=StringIO())

        assert not media_storage.exists(seed_media_module.MEDIA_SEED_MARKER)

    def test_symlinks_are_ignored(
        self, media_storage, media_source, tmp_path
    ):
        outside = tmp_path / "outside.txt"
        outside.write_bytes(b"secret")
        link = media_source / "product_images" / "link.webp"
        try:
            link.symlink_to(outside)
        except OSError:
            pytest.skip("symlinks are not available")

        call_command("seed_media", stdout=StringIO())

        assert not media_storage.exists("product_images/link.webp")

    def test_missing_source_raises(
        self, media_storage, tmp_path, monkeypatch
    ):
        monkeypatch.setattr(
            seed_media_module,
            "MEDIA_SOURCE",
            tmp_path / "missing",
        )

        with pytest.raises(CommandError):
            call_command("seed_media", stdout=StringIO())
