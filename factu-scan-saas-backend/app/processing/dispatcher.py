import logging
from datetime import timedelta

from app.db.base import utc_now
from app.db.session import SessionFactory
from app.processing.repository import ProcessingRepository

logger = logging.getLogger(__name__)


def dispatch_due(session_factory=SessionFactory, publish=None):
    if publish is None:
        from app.processing.celery_app import celery_app

        def publish(invoice_id):
            celery_app.send_task("factuscan.process_invoice", args=[str(invoice_id)], retry=False)

    with session_factory() as db:
        for job in ProcessingRepository(db).due_jobs():
            publish(job.invoice_id)
            # Re-publish a lost/unclaimed message; claiming and results are idempotent.
            job.next_dispatch_at = utc_now() + timedelta(seconds=60)
        db.commit()


def dispatch_loop(stop):
    while not stop.is_set():
        try:
            dispatch_due()
        except Exception:
            logger.exception("Outbox dispatch failed; durable jobs will be retried")
        stop.wait(3)
