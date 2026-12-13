from django.db import migrations


def normalize_user_emails(apps, schema_editor):
    User = apps.get_model("users", "User")
    seen = {}
    conflicts = []

    for user in User.objects.order_by("pk").iterator():
        email = (user.email or "").strip().lower()
        if not email:
            continue

        if email in seen:
            conflicts.append((seen[email], user.pk, email))
            continue

        if User.objects.filter(email=email).exclude(pk=user.pk).exists():
            conflicts.append((None, user.pk, email))
            seen[email] = user.pk
            continue

        seen[email] = user.pk
        if email != user.email:
            User.objects.filter(pk=user.pk).update(email=email)

    if conflicts:
        details = ", ".join(
            f"{email!r} (user ids: {first_id if first_id else 'existing'}, {second_id})"
            for first_id, second_id, email in conflicts
        )
        raise RuntimeError(
            "Case-insensitive duplicate user emails must be resolved "
            f"before deploying: {details}"
        )


class Migration(migrations.Migration):
    dependencies = [
        ("users", "0003_alter_profile_phone"),
    ]

    operations = [
        migrations.RunPython(normalize_user_emails, migrations.RunPython.noop),
    ]
