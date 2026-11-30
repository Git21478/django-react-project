import os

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
CSRF_TRUSTED_ORIGINS = ["https://djangostore.ru", "https://www.djangostore.ru"]
# CSRF_TRUSTED_ORIGINS = os.getenv('CSRF_TRUSTED_ORIGINS')

CORS_ALLOW_CREDENTIALS = True
CORS_ALLOWED_ORIGINS = ["https://djangostore.ru", "https://www.djangostore.ru"]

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