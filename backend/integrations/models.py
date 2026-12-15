from django.db import models
from django.utils import timezone


class ExchangeRate(models.Model):
    currency = models.CharField(max_length=3, unique=True)
    rate = models.DecimalField(max_digits=18, decimal_places=6)
    fetched_at = models.DateTimeField(default=timezone.now)
    source = models.CharField(max_length=50, default="cbr")

    class Meta:
        verbose_name = "Курс валюты"
        verbose_name_plural = "Курсы валют"
        ordering = ["currency"]

    def __str__(self):
        return f"1 {self.currency} = {self.rate} RUB"
