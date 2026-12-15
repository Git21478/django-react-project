from decimal import Decimal

from asgiref.sync import async_to_sync
from django.conf import settings
from django.core.cache import cache
from django.db import transaction
from django.utils import timezone

from .clients.currency import CurrencyFetchError, fetch_rates
from .constants import (
    BASE_CURRENCY,
    RATES_CACHE_KEY,
    RATES_LAST_GOOD_KEY,
    RATES_REFRESH_COOLDOWN_KEY,
    RATES_REFRESH_LOCK_KEY,
    SUPPORTED_CURRENCIES,
)
from .locks import LockNotAcquired, cache_lock
from .models import ExchangeRate


def _rates_payload(rates: dict[str, Decimal], updated_at) -> dict:
    return {
        "base": BASE_CURRENCY,
        "rates": {currency: str(rate) for currency, rate in rates.items()},
        "updated_at": updated_at.isoformat() if updated_at else None,
    }


def get_rates() -> dict:
    cached = cache.get(RATES_CACHE_KEY) or cache.get(RATES_LAST_GOOD_KEY)
    if cached:
        return cached
    db_rates = list(ExchangeRate.objects.all())
    if not db_rates:
        if not cache.get(RATES_REFRESH_COOLDOWN_KEY):
            try:
                refreshed = refresh_rates()
            except CurrencyFetchError:
                refreshed = None
                cache.set(RATES_REFRESH_COOLDOWN_KEY, "1", timeout=60)
            if refreshed:
                return refreshed
        return _rates_payload({}, None)
    rates = {item.currency: item.rate for item in db_rates}
    updated_at = max(item.fetched_at for item in db_rates)
    payload = _rates_payload(rates, updated_at)
    cache.set(RATES_CACHE_KEY, payload, timeout=settings.CURRENCY_RATES_CACHE_TTL)
    return payload


def refresh_rates(transport=None) -> dict | None:
    try:
        with cache_lock(RATES_REFRESH_LOCK_KEY, timeout=60):
            fetched = async_to_sync(fetch_rates)(transport=transport)
            missing = set(SUPPORTED_CURRENCIES) - set(fetched)
            if missing:
                raise CurrencyFetchError(
                    f"Incomplete currency response: {', '.join(sorted(missing))}"
                )
            now = timezone.now()
            with transaction.atomic():
                for currency, rate in fetched.items():
                    ExchangeRate.objects.update_or_create(
                        currency=currency,
                        defaults={"rate": rate, "fetched_at": now, "source": "cbr"},
                    )
            payload = _rates_payload(fetched, now)
            cache.set(
                RATES_CACHE_KEY,
                payload,
                timeout=settings.CURRENCY_RATES_CACHE_TTL,
            )
            cache.set(RATES_LAST_GOOD_KEY, payload, timeout=None)
            return payload
    except LockNotAcquired:
        return None


def get_rate(currency: str) -> Decimal | None:
    currency = (currency or BASE_CURRENCY).upper()
    if currency == BASE_CURRENCY:
        return Decimal("1")
    if currency not in SUPPORTED_CURRENCIES:
        return None
    payload = get_rates()
    value = payload["rates"].get(currency)
    if value is None:
        return None
    rate = Decimal(str(value))
    if rate <= 0:
        return None
    return rate


def convert_from_rub(amount, currency: str) -> Decimal | None:
    rate = get_rate(currency)
    if rate is None:
        return None
    return (Decimal(amount) / rate).quantize(Decimal("0.01"))
