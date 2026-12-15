from celery import shared_task

from .clients.currency import CurrencyFetchError
from .services import refresh_rates


@shared_task(
    autoretry_for=(CurrencyFetchError,),
    retry_backoff=True,
    retry_kwargs={"max_retries": 3},
)
def refresh_currency_rates():
    return refresh_rates()
