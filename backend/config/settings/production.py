import os

from django.core.exceptions import ImproperlyConfigured
from dotenv import load_dotenv

load_dotenv(".env.production")

from .base import *

SECRET_KEY = os.getenv("SECRET_KEY")
ALLOWED_HOSTS = [
    "djangostore.ru",
    "www.djangostore.ru",
    "localhost",
    "127.0.0.1",
    "backend-container",
    "::1",
]

CSRF_COOKIE_SECURE = True
CSRF_COOKIE_HTTPONLY = False
SESSION_COOKIE_SECURE = True
CSRF_TRUSTED_ORIGINS = ["https://djangostore.ru", "https://www.djangostore.ru"]
# CSRF_TRUSTED_ORIGINS = os.getenv('CSRF_TRUSTED_ORIGINS')

CORS_ALLOW_CREDENTIALS = True
CORS_ALLOWED_ORIGINS = ["https://djangostore.ru", "https://www.djangostore.ru"]

# Email
EMAIL_BACKEND = os.getenv(
    "EMAIL_BACKEND",
    "django.core.mail.backends.smtp.EmailBackend",
)
EMAIL_HOST = os.getenv("EMAIL_HOST", "")
EMAIL_PORT = int(os.getenv("EMAIL_PORT", "587"))
EMAIL_HOST_USER = os.getenv("EMAIL_HOST_USER", "")
EMAIL_HOST_PASSWORD = os.getenv("EMAIL_HOST_PASSWORD", "")
EMAIL_USE_TLS = os.getenv("EMAIL_USE_TLS", "True").lower() in ("true", "1")
EMAIL_TIMEOUT = int(os.getenv("EMAIL_TIMEOUT", "10"))
DEFAULT_FROM_EMAIL = os.getenv(
    "DEFAULT_FROM_EMAIL", "noreply@djangostore.ru"
)
FRONTEND_URL = os.getenv("FRONTEND_URL", "https://djangostore.ru")

PAYMENTS_MODE = "yookassa_test"
if os.getenv("PAYMENTS_MODE") not in (None, "", "yookassa_test"):
    raise ImproperlyConfigured("Production allows only yookassa_test payments mode")
YOOKASSA_API_URL = os.getenv(
    "YOOKASSA_API_URL", "https://api.yookassa.ru/v3"
).rstrip("/")
if YOOKASSA_API_URL != "https://api.yookassa.ru/v3":
    raise ImproperlyConfigured("Unsupported YooKassa API URL in production")
_yookassa_shop_id = os.getenv("YOOKASSA_SHOP_ID", "")
_yookassa_secret = os.getenv("YOOKASSA_SECRET_KEY", "")
if not _yookassa_shop_id or _yookassa_shop_id == "mock_shop":
    raise ImproperlyConfigured("Test YooKassa shop id is required in production")
if not _yookassa_secret or _yookassa_secret == "mock_secret":
    raise ImproperlyConfigured("Test YooKassa secret key is required in production")
if _yookassa_secret.startswith("live_") or not _yookassa_secret.startswith("test_"):
    raise ImproperlyConfigured("Only test YooKassa keys are allowed in production")
YOOKASSA_SHOP_ID = _yookassa_shop_id
YOOKASSA_SECRET_KEY = _yookassa_secret
YOOKASSA_RETURN_URL = os.getenv(
    "YOOKASSA_RETURN_URL",
    f"{FRONTEND_URL.rstrip('/')}/orders/{{token}}",
)
if not YOOKASSA_RETURN_URL.startswith("https://"):
    raise ImproperlyConfigured("YOOKASSA_RETURN_URL must use HTTPS in production")

# Debug toolbar is development-only.
INSTALLED_APPS = [app for app in INSTALLED_APPS if app != "debug_toolbar"]
MIDDLEWARE = [
    middleware
    for middleware in MIDDLEWARE
    if middleware != "debug_toolbar.middleware.DebugToolbarMiddleware"
]

SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
USE_X_FORWARDED_HOST = True
USE_X_FORWARDED_PORT = True

# S3
STORAGES = {
    "default": {
        "BACKEND": "storages.backends.s3.S3Storage",
    },
    "staticfiles": {
        "BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage",
    },
}

AWS_S3_CUSTOM_DOMAIN = os.getenv("DOMAIN_NAME", "djangostore.ru")
AWS_DEFAULT_ACL = None
AWS_QUERYSTRING_AUTH = False
AWS_LOCATION = "media"

MEDIA_URL = "/media/"
MEDIA_ROOT = "/app/media"

# Redis
CACHES = {
    "default": {
        "BACKEND": "django_redis.cache.RedisCache",
        "LOCATION": os.getenv("REDIS_LOCATION_DEFAULT", None),
        "OPTIONS": {
            "CLIENT_CLASS": "django_redis.client.DefaultClient",
            "PASSWORD": os.getenv("REDIS_PASSWORD", None),
            "SOCKET_CONNECTION_TIMEOUT": 5,
            "SOCKET_TIMEOUT": 5,
            "RETRY_ON_TIMEOUT": True,
            "MAX_CONNECTIONS": 1000,
            "CONNECTION_POOL_CLASS": "redis.BlockingConnectionPool",
            "CONNECTION_POOL_CLASS_KWARGS": {
                "max_connections": int(os.getenv("REDIS_MAX_CONNECTIONS", "100")),
                "timeout": int(os.getenv("REDIS_SOCKET_TIMEOUT", "10")),
            }
        }
    },

    "sessions": {
        "BACKEND": "django_redis.cache.RedisCache",
        "LOCATION": os.getenv("REDIS_LOCATION_SESSIONS", None),
        "OPTIONS": {
            "CLIENT_CLASS": "django_redis.client.DefaultClient",
            "PASSWORD": os.getenv("REDIS_PASSWORD", None),
            "SOCKET_CONNECTION_TIMEOUT": 5,
            "SOCKET_TIMEOUT": 5,
            "RETRY_ON_TIMEOUT": True,
            "MAX_CONNECTIONS": 1000,
            "CONNECTION_POOL_CLASS": "redis.BlockingConnectionPool",
            "CONNECTION_POOL_CLASS_KWARGS": {
                "max_connections": int(os.getenv("REDIS_MAX_CONNECTIONS", "100")),
                "timeout": int(os.getenv("REDIS_SOCKET_TIMEOUT", "10")),
            }
        }
    }
}