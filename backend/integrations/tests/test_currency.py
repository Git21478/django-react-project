import asyncio
from decimal import Decimal

import httpx
import pytest
from django.core.cache import cache
from django.urls import reverse

from integrations.clients.currency import CurrencyFetchError, fetch_rates, parse_cbr_rates
from integrations.constants import RATES_CACHE_KEY, RATES_LAST_GOOD_KEY
from integrations.models import ExchangeRate
from integrations.services import convert_from_rub, get_rate, get_rates, refresh_rates

pytestmark = pytest.mark.django_db

SAMPLE_XML = """<?xml version="1.0" encoding="windows-1251"?>
<ValCurs Date="14.12.2026" name="Foreign Currency Market">
  <Valute ID="R01235">
    <NumCode>840</NumCode>
    <CharCode>USD</CharCode>
    <Nominal>1</Nominal>
    <Name>Доллар США</Name>
    <Value>92,5000</Value>
  </Valute>
  <Valute ID="R01239">
    <NumCode>978</NumCode>
    <CharCode>EUR</CharCode>
    <Nominal>1</Nominal>
    <Name>Евро</Name>
    <Value>100,1200</Value>
  </Valute>
  <Valute ID="R01375">
    <NumCode>156</NumCode>
    <CharCode>CNY</CharCode>
    <Nominal>10</Nominal>
    <Name>Юань</Name>
    <Value>127,0000</Value>
  </Valute>
  <Valute ID="R99999">
    <NumCode>999</NumCode>
    <CharCode>XXX</CharCode>
    <Nominal>1</Nominal>
    <Name>Other</Name>
    <Value>1,0000</Value>
  </Valute>
</ValCurs>
""".encode("windows-1251")


@pytest.fixture(autouse=True)
def clear_cache():
    cache.clear()
    yield
    cache.clear()


def test_parse_cbr_rates_normalizes_nominal():
    rates = parse_cbr_rates(SAMPLE_XML)
    assert rates["USD"] == Decimal("92.500000")
    assert rates["EUR"] == Decimal("100.120000")
    assert rates["CNY"] == Decimal("12.700000")
    assert "XXX" not in rates


def test_parse_cbr_rates_invalid_xml():
    with pytest.raises(CurrencyFetchError):
        parse_cbr_rates(b"not xml")


def test_fetch_rates_with_mock_transport():
    transport = httpx.MockTransport(lambda request: httpx.Response(200, content=SAMPLE_XML))
    rates = asyncio.run(fetch_rates(transport=transport))
    assert rates["USD"] == Decimal("92.500000")


def test_refresh_rates_saves_db_and_cache():
    def handler(request):
        return httpx.Response(200, content=SAMPLE_XML)

    transport = httpx.MockTransport(handler)
    payload = refresh_rates(transport=transport)
    assert payload["base"] == "RUB"
    assert ExchangeRate.objects.count() == 3
    usd = ExchangeRate.objects.get(currency="USD")
    assert usd.rate == Decimal("92.500000")
    assert cache.get(RATES_CACHE_KEY)["rates"]["EUR"] == "100.120000"
    assert cache.get(RATES_LAST_GOOD_KEY) is not None


def test_get_rates_falls_back_to_db():
    ExchangeRate.objects.create(currency="USD", rate=Decimal("90.000000"))
    payload = get_rates()
    assert payload["rates"]["USD"] == "90.000000"
    assert payload["base"] == "RUB"


def test_convert_from_rub_uses_cached_rate():
    ExchangeRate.objects.create(currency="USD", rate=Decimal("92.500000"))
    assert get_rate("USD") == Decimal("92.500000")
    assert convert_from_rub(Decimal("9250.00"), "USD") == Decimal("100.00")
    assert convert_from_rub(Decimal("100.00"), "RUB") == Decimal("100.00")
    assert get_rate("GBP") is None


def test_rates_api(api_client):
    ExchangeRate.objects.create(currency="EUR", rate=Decimal("100.120000"))
    cache.clear()
    response = api_client.get(reverse("rates"))
    assert response.status_code == 200
    assert response.data["base"] == "RUB"
    assert response.data["rates"]["EUR"] == "100.120000"
