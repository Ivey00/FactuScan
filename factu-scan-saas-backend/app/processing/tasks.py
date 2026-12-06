from uuid import UUID

from app.processing.celery_app import celery_app
from app.processing.pipeline import process_invoice


@celery_app.task(name="factuscan.process_invoice")
def process(invoice_id: str):
    process_invoice(UUID(invoice_id))
