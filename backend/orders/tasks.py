from celery import shared_task

from .services import (
    process_paid_order_service,
    reconcile_pending_payments_service,
)


@shared_task(
    autoretry_for=(Exception,),
    retry_backoff=True,
    retry_kwargs={"max_retries": 3},
)
def process_paid_order(order_id: int) -> bool:
    return process_paid_order_service(order_id)


@shared_task
def reconcile_pending_payments() -> int:
    return reconcile_pending_payments_service()
