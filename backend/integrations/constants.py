SUPPORTED_CURRENCIES = ("USD", "EUR", "CNY")
BASE_CURRENCY = "RUB"

RATES_CACHE_KEY = "rates:latest"
RATES_LAST_GOOD_KEY = "rates:last_good"
RATES_REFRESH_LOCK_KEY = "rates:refresh:lock"
RATES_REFRESH_COOLDOWN_KEY = "rates:refresh:cooldown"

PAYMENT_CREATE_LOCK_KEY = "payment:create:{order_id}"
WEBHOOK_EVENT_KEY = "webhook:event:{payment_key}:{event_type}"
PROCESS_PAID_ORDER_LOCK_KEY = "order:process_paid:{order_id}"
RECONCILE_LOCK_KEY = "reconcile:pending:lock"
