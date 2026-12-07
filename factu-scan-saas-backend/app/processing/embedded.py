"""Opt-in single-process OCR runner for small, sleeping free-tier deployments.

The existing PostgreSQL jobs, claim leases, retries, and OCR pipeline stay authoritative.
Celery remains the default for normal/local deployments.
"""
import logging

from app.db.session import SessionFactory
from app.processing.repository import ProcessingRepository

logger = logging.getLogger(__name__)


def process_one(session_factory=SessionFactory, process=None):
    with session_factory() as db:
        jobs = ProcessingRepository(db).due_jobs()
        invoice_id = jobs[0].invoice_id if jobs else None
        # Release dispatcher locks before the pipeline takes its own atomic claim.
        db.commit()
    if invoice_id is None:
        return False
    if process is None:
        from app.processing.pipeline import process_invoice
        process = process_invoice
    process(invoice_id)
    return True


def processing_loop(stop):
    while not stop.is_set():
        try:
            if process_one():
                continue
        except Exception:
            logger.exception("Embedded OCR failed; durable jobs remain available for retry")
        stop.wait(3)
