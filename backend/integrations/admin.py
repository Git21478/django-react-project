from django.contrib import admin

from .models import ExchangeRate


@admin.register(ExchangeRate)
class ExchangeRateAdmin(admin.ModelAdmin):
    list_display = ["currency", "rate", "fetched_at", "source"]
    readonly_fields = ["currency", "rate", "fetched_at", "source"]
    ordering = ["currency"]
