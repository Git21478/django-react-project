import os
import subprocess
import sys

import pytest

pytestmark = pytest.mark.django_db


def run_production_check(overrides):
    env = os.environ.copy()
    env.pop("DJANGO_ENV", None)
    env.update(
        {
            "PAYMENTS_MODE": "yookassa_test",
            "YOOKASSA_API_URL": "https://api.yookassa.ru/v3",
            "YOOKASSA_SHOP_ID": "123456",
            "YOOKASSA_SECRET_KEY": "test_secret",
            "YOOKASSA_RETURN_URL": "https://djangostore.ru/orders/{token}",
            "FRONTEND_URL": "https://djangostore.ru",
        }
    )
    env.update(overrides)
    return subprocess.run(
        [sys.executable, "-c", "import config.settings.production"],
        cwd="/app",
        env=env,
        capture_output=True,
        text=True,
    )


def test_production_rejects_live_mode():
    result = run_production_check({"PAYMENTS_MODE": "live"})
    assert result.returncode != 0
    assert "yookassa_test" in result.stderr


def test_production_rejects_live_secret():
    result = run_production_check({"YOOKASSA_SECRET_KEY": "live_secret"})
    assert result.returncode != 0
    assert "Only test YooKassa keys" in result.stderr


def test_production_rejects_unknown_payment_url():
    result = run_production_check(
        {"YOOKASSA_API_URL": "https://payments.example.com/v3"}
    )
    assert result.returncode != 0
    assert "Unsupported YooKassa API URL" in result.stderr


def test_production_rejects_mock_url():
    result = run_production_check({"YOOKASSA_API_URL": "http://mock-yookassa:8080"})
    assert result.returncode != 0
    assert "Unsupported YooKassa API URL" in result.stderr


def test_production_rejects_mock_secret():
    result = run_production_check({"YOOKASSA_SECRET_KEY": "mock_secret"})
    assert result.returncode != 0
    assert "Test YooKassa secret key is required" in result.stderr


def test_production_rejects_unknown_secret_type():
    result = run_production_check({"YOOKASSA_SECRET_KEY": "sk_live_123"})
    assert result.returncode != 0
    assert "Only test YooKassa keys" in result.stderr


def test_production_accepts_test_mode():
    result = run_production_check({})
    assert result.returncode == 0
