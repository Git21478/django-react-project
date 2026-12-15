from decimal import Decimal, InvalidOperation

import httpx
from defusedxml import ElementTree

from django.conf import settings

from integrations.constants import SUPPORTED_CURRENCIES


class CurrencyFetchError(Exception):
    pass


def parse_cbr_rates(content: bytes) -> dict[str, Decimal]:
    try:
        root = ElementTree.fromstring(content)
    except Exception as exc:
        raise CurrencyFetchError("Invalid currency response") from exc

    rates: dict[str, Decimal] = {}
    for valute in root.findall("Valute"):
        char_code = valute.findtext("CharCode")
        if char_code not in SUPPORTED_CURRENCIES:
            continue
        nominal_text = valute.findtext("Nominal") or "1"
        value_text = valute.findtext("Value")
        if not value_text:
            continue
        try:
            nominal = Decimal(nominal_text.replace(",", "."))
            value = Decimal(value_text.replace(",", ".").replace(" ", ""))
            if nominal <= 0 or value <= 0:
                continue
            rates[char_code] = (value / nominal).quantize(Decimal("0.000001"))
        except (InvalidOperation, ZeroDivisionError):
            continue

    if not rates:
        raise CurrencyFetchError("No supported currencies in response")
    return rates


async def fetch_rates(transport: httpx.AsyncBaseTransport | None = None) -> dict[str, Decimal]:
    url = settings.CURRENCY_RATES_URL
    timeout = settings.CURRENCY_RATES_TIMEOUT
    try:
        async with httpx.AsyncClient(
            timeout=timeout,
            transport=transport,
            follow_redirects=True,
        ) as client:
            response = await client.get(url)
            response.raise_for_status()
    except httpx.HTTPError as exc:
        raise CurrencyFetchError(str(exc)) from exc

    return parse_cbr_rates(response.content)
