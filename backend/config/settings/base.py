import os
from pathlib import Path
from urllib.parse import quote

BASE_DIR = Path(__file__).resolve().parent.parent.parent

DEBUG = os.getenv("DEBUG", "False").lower() in ("true", "1")

SESSION_ENGINE = "django.contrib.sessions.backends.cache"
SESSION_CACHE_ALIAS = "sessions"
SESSION_COOKIE_AGE = 30 * 24 * 60 * 60  # 30 дней
SESSION_SAVE_EVERY_REQUEST = True
SESSION_EXPIRE_AT_BROWSER_CLOSE = False

REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": (
        "rest_framework.authentication.SessionAuthentication",
    ),
    "DEFAULT_PERMISSION_CLASSES": [
        "rest_framework.permissions.AllowAny",
    ],
    "DEFAULT_SCHEMA_CLASS": "drf_spectacular.openapi.AutoSchema",
}

STATIC_URL = "/static/"
STATIC_ROOT = os.path.join(BASE_DIR, "staticfiles")
STATICFILES_DIRS = [BASE_DIR / "static"]

SPECTACULAR_SETTINGS = {
    "TITLE": "djangostore.ru",
    "DESCRIPTION": "# Интернет-магазин электроники",
    "VERSION": "1.0.0",
    "SERVE_INCLUDE_SCHEMA": False,
    "SWAGGER_UI_FAVICON_HREF": "/static/favicon.png",
    "SERVE_PERMISSIONS": ["rest_framework.permissions.IsAdminUser"],
    "SERVE_AUTHENTICATION": ["rest_framework.authentication.SessionAuthentication"],
    "SORT_OPERATION_PARAMETERS": False,
    "TAGS": [
        {"name": "Пользователи"},
        {"name": "Профили пользователей"},
        {"name": "Аутентификация"},

        {"name": "Товары"},
        {"name": "Отзывы"},
        {"name": "Категории"},
        {"name": "Бренды"},
        {"name": "Избранные товары"},
        {"name": "Корзины"},
        {"name": "Заказы"},
        {"name": "Интеграции"},
    ],
}

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "users.apps.UsersConfig",
    "products.apps.ProductsConfig",
    "orders.apps.OrdersConfig",
    "integrations.apps.IntegrationsConfig",
    "rest_framework",
    "corsheaders",
    "django_cleanup",
    "django_rest_passwordreset",
    "health_check",
    "storages",
    "debug_toolbar",
    "drf_spectacular",
]

MIDDLEWARE = [
    "corsheaders.middleware.CorsMiddleware",
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
    "debug_toolbar.middleware.DebugToolbarMiddleware",
]

CORS_ALLOW_HEADERS = [
    "accept",
    "accept-encoding",
    "authorization",
    "content-type",
    "dnt",
    "origin",
    "user-agent",
    "x-csrftoken",
    "x-requested-with",
]

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.postgresql",
        "NAME": os.getenv("POSTGRES_DB"),
        "USER": os.getenv("POSTGRES_USER"),
        "PASSWORD": os.getenv("POSTGRES_PASSWORD"),
        "HOST": os.getenv("POSTGRES_HOST"),
        "PORT": os.getenv("POSTGRES_PORT"),
    }
}

ROOT_URLCONF = "config.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [os.path.join(BASE_DIR, "templates")],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.debug",
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]

WSGI_APPLICATION = "config.wsgi.application"

AUTH_PASSWORD_VALIDATORS = [
    {
        "NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator",
    },
    {
        "NAME": "django.contrib.auth.password_validation.MinimumLengthValidator",
    },
    {
        "NAME": "django.contrib.auth.password_validation.CommonPasswordValidator",
    },
    {
        "NAME": "django.contrib.auth.password_validation.NumericPasswordValidator",
    },
]

LANGUAGE_CODE = "ru"

TIME_ZONE = "Europe/Moscow"

USE_I18N = True

USE_TZ = True

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

AUTH_USER_MODEL = "users.User"

AUTHENTICATION_BACKENDS = [
    "django.contrib.auth.backends.ModelBackend",
]

EMAIL_BACKEND = "django.core.mail.backends.console.EmailBackend"

# S3
AWS_ACCESS_KEY_ID = os.environ.get("AWS_ACCESS_KEY_ID")
AWS_SECRET_ACCESS_KEY = os.environ.get("AWS_SECRET_ACCESS_KEY")
AWS_STORAGE_BUCKET_NAME = os.environ.get("AWS_STORAGE_BUCKET_NAME")
AWS_S3_ENDPOINT_URL = os.environ.get("AWS_S3_ENDPOINT_URL")
AWS_S3_REGION_NAME = "ru-central1"
AWS_S3_URL_EXPIRATION = 900
AWS_S3_SIGNATURE_VERSION = "s3v4"
AWS_S3_ADDRESSING_STYLE = "path"

CURRENCY_RATES_URL = os.getenv(
    "CURRENCY_RATES_URL",
    "https://www.cbr.ru/scripts/XML_daily.asp",
)
CURRENCY_RATES_TIMEOUT = float(os.getenv("CURRENCY_RATES_TIMEOUT", "5"))
CURRENCY_RATES_CACHE_TTL = int(os.getenv("CURRENCY_RATES_CACHE_TTL", "7200"))

PAYMENTS_MODE = os.getenv("PAYMENTS_MODE", "mock")
YOOKASSA_API_URL = os.getenv("YOOKASSA_API_URL", "http://mock-yookassa:8080")
YOOKASSA_SHOP_ID = os.getenv("YOOKASSA_SHOP_ID", "mock_shop")
YOOKASSA_SECRET_KEY = os.getenv("YOOKASSA_SECRET_KEY", "mock_secret")
YOOKASSA_TIMEOUT = float(os.getenv("YOOKASSA_TIMEOUT", "10"))
YOOKASSA_RETURN_URL = os.getenv(
    "YOOKASSA_RETURN_URL",
    "http://localhost/orders/{token}",
)

RABBITMQ_USER = os.getenv("RABBITMQ_DEFAULT_USER", "djangostore")
RABBITMQ_PASSWORD = os.getenv("RABBITMQ_DEFAULT_PASS", "djangostore_password")
CELERY_BROKER_URL = os.getenv(
    "CELERY_BROKER_URL",
    "amqp://{}:{}@rabbitmq:5672//".format(
        quote(RABBITMQ_USER, safe=""),
        quote(RABBITMQ_PASSWORD, safe=""),
    ),
)
_redis_default = os.getenv("REDIS_LOCATION_DEFAULT", "redis://redis:6379/0")
CELERY_RESULT_BACKEND = os.getenv(
    "CELERY_RESULT_BACKEND",
    _redis_default.rsplit("/", 1)[0] + "/3"
    if "/" in _redis_default
    else "redis://redis:6379/3",
)
CELERY_TASK_ALWAYS_EAGER = os.getenv("CELERY_TASK_ALWAYS_EAGER", "False").lower() in (
    "true",
    "1",
)
CELERY_TASK_EAGER_PROPAGATES = CELERY_TASK_ALWAYS_EAGER
CELERY_TASK_ACKS_LATE = True
CELERY_TASK_DEFAULT_QUEUE = "default"
CELERY_WORKER_PREFETCH_MULTIPLIER = 1
CELERY_TASK_REJECT_ON_WORKER_LOST = True
CELERY_TIMEZONE = TIME_ZONE
CELERY_BEAT_SCHEDULE = {
    "refresh-currency-rates": {
        "task": "integrations.tasks.refresh_currency_rates",
        "schedule": 3600.0,
    },
    "reconcile-pending-payments": {
        "task": "orders.tasks.reconcile_pending_payments",
        "schedule": 60.0,
    },
}