from django.contrib.auth.models import UserManager as DjangoUserManager
from django.core.validators import RegexValidator
from django.db import models

from .custom_classes import AbstractUser


class EmailUserManager(DjangoUserManager):
    def get_by_natural_key(self, username):
        if not username or not username.strip():
            raise self.model.DoesNotExist

        normalized = username.strip()
        lookup = {self.model.USERNAME_FIELD: normalized.lower()}
        user = self.filter(**lookup).first()
        if user is not None:
            return user

        matches = list(
            self.filter(
                **{f"{self.model.USERNAME_FIELD}__iexact": normalized}
            )[:2]
        )
        if not matches:
            raise self.model.DoesNotExist
        if len(matches) > 1:
            raise self.model.DoesNotExist
        return matches[0]


class User(AbstractUser):
    email = models.EmailField(max_length=100, unique=True)

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = ["username"]

    objects = EmailUserManager()

    def clean(self):
        super().clean()
        if self.email:
            self.email = self.email.strip().lower()

    def save(self, *args, **kwargs):
        if self.email:
            self.email = self.email.strip().lower()
        super().save(*args, **kwargs)

    def __str__(self):
        return self.username


class Profile(models.Model):
    user = models.OneToOneField(
        User,
        on_delete=models.CASCADE,
        primary_key=True,
        related_name="profile",
        verbose_name="Пользователь",
    )
    avatar = models.ImageField(upload_to="profile_avatars/")
    phone = models.CharField(
        verbose_name="Номер телефона",
        max_length=12,
        unique=True,
        blank=True,
        null=True,
        validators=[
            RegexValidator(
                regex=r"^\+?\d{10,11}$",
                message="Введите номер телефона в формате +79991234567 или 89991234567",
            )
        ],
    )
    city = models.CharField(
        max_length=100,
        blank=True,
        default="",
        verbose_name="Город",
    )

    class Meta:
        verbose_name = "Профиль"
        verbose_name_plural = "Профили"

    def __str__(self):
        return self.user.username
