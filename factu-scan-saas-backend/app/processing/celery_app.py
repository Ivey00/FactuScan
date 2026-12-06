from celery import Celery

from app.core.config import get_settings

settings = get_settings()
celery_app = Celery("factuscan", broker=settings.celery_broker_url,
                    backend=settings.celery_result_backend, include=["app.processing.tasks"])
celery_app.conf.update(
    task_default_queue=settings.celery_queue, task_serializer="json", accept_content=["json"],
    result_serializer="json", timezone="UTC", enable_utc=True,
    task_acks_late=True, task_reject_on_worker_lost=True, task_ignore_result=True,
    worker_prefetch_multiplier=1, broker_connection_retry_on_startup=True,
    broker_transport_options={"visibility_timeout": 900, "socket_timeout": 3, "socket_connect_timeout": 3},
)

# Import signal handlers only after the app exists (they import the app on dispatch).
from app.processing import lifecycle  # noqa: E402, F401
