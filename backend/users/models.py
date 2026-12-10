from django.core.validators import RegexValidator
from django.db import models

from .custom_classes import AbstractUser


class User(AbstractUser):
    email = models.EmailField(max_length=100, unique=True)

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = ["username"]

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
