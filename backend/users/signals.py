import logging

from django.conf import settings
from django.core.mail import EmailMultiAlternatives, send_mail
from django.db.models.signals import post_save
from django.dispatch import receiver
from django.template.loader import render_to_string
from django_rest_passwordreset.signals import reset_password_token_created

from .models import Profile, User

logger = logging.getLogger(__name__)


@receiver(post_save, sender=User)
def create_profile(sender, instance, created, **kwargs):
    if created:
        Profile.objects.create(user=instance)


@receiver(post_save, sender=User)
def send_welcome_message(sender, instance, created, **kwargs):
    if created and instance.email:
        try:
            send_mail(
                f"Welcome, {instance.username}!",
                "Ваша регистрация успешно завершена.",
                settings.DEFAULT_FROM_EMAIL,
                [instance.email],
            )
        except Exception:
            logger.exception("Не удалось отправить приветственное письмо")


@receiver(reset_password_token_created)
def password_reset_token_created(
    sender,
    instance,
    reset_password_token,
    *args,
    **kwargs,
):
    request = instance.request
    frontend_url = getattr(settings, "FRONTEND_URL", "")
    if not frontend_url:
        frontend_url = f"{request.scheme}://{request.get_host()}"

    context = {
        "current_user": reset_password_token.user,
        "username": reset_password_token.user.username,
        "email": reset_password_token.user.email,
        "reset_password_url": (
            f"{frontend_url.rstrip('/')}/password-reset/confirm"
            f"?token={reset_password_token.key}"
        ),
    }

    email_html_message = render_to_string("email/user_reset_password.html", context)
    email_plaintext_message = render_to_string("email/user_reset_password.txt", context)

    msg = EmailMultiAlternatives(
        # title:
        "Password Reset for {title}".format(title="djangostore.ru"),
        # message:
        email_plaintext_message,
        # from:
        settings.DEFAULT_FROM_EMAIL,
        # to:
        [reset_password_token.user.email],
    )
    msg.attach_alternative(email_html_message, "text/html")
    try:
        msg.send()
    except Exception:
        logger.exception("Не удалось отправить письмо сброса пароля")
