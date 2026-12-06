from datetime import timedelta
from uuid import UUID, uuid4

from sqlalchemy import delete, or_, select
from sqlalchemy.orm import Session

from app.db.base import utc_now
from app.modules.invoices.models import Invoice, InvoiceExtraction, ValidationIssue
from app.processing.models import ProcessingJob
from app.processing.normalization import normalized


class ProcessingRepository:
    def __init__(self, db: Session):
        self.db = db

    def due_jobs(self):
        now = utc_now()
        return self.db.scalars(select(ProcessingJob).where(
            ProcessingJob.completed_at.is_(None), ProcessingJob.next_dispatch_at <= now,
            or_(ProcessingJob.lease_until.is_(None), ProcessingJob.lease_until < now)
        ).order_by(ProcessingJob.next_dispatch_at).with_for_update(skip_locked=True).limit(10)).all()

    def locked_job(self, invoice_id: UUID):
        return self.db.scalar(select(ProcessingJob).where(
            ProcessingJob.invoice_id == invoice_id).with_for_update())

    def claim(self, invoice_id: UUID):
        job = self.locked_job(invoice_id)
        now = utc_now()
        if not job or job.completed_at or (job.lease_until and job.lease_until > now):
            return None
        invoice = self.db.get(Invoice, invoice_id)
        if invoice.deleted_at is not None:
            job.completed_at, job.lease_until, job.lease_token = now, None, None
            return None
        if job.attempts >= 3:
            invoice.status = "failed"
            invoice.processing_error = "Traitement interrompu après trois tentatives. Vous pouvez le relancer."
            job.completed_at = now
            return None
        job.attempts += 1
        job.lease_token = str(uuid4())
        job.lease_until = now + timedelta(minutes=15)
        invoice.processing_error, invoice.updated_at = None, now
        return invoice, job.lease_token

    def duplicate(self, invoice: Invoice, fields) -> bool:
        supplier, number = fields.supplier.value, fields.invoice_number.value
        if not supplier or not number:
            return False
        return self.db.scalar(select(Invoice.id).where(
            Invoice.organization_id == invoice.organization_id, Invoice.id != invoice.id,
            Invoice.status != "rejected", Invoice.deleted_at.is_(None),
            Invoice.supplier_key == normalized(supplier), Invoice.number_key == normalized(number)
        ).limit(1)) is not None

    def save_result(self, invoice: Invoice, fields, lines, tokens, issues, version="layout-context-v6"):
        from app.modules.reviews.repository import ReviewRepository
        state = ReviewRepository(self.db).state(invoice.id)
        if state:
            state.confirmed_fields = []
        self.db.execute(delete(InvoiceExtraction).where(InvoiceExtraction.invoice_id == invoice.id))
        self.db.execute(delete(ValidationIssue).where(ValidationIssue.invoice_id == invoice.id))
        self.db.add(InvoiceExtraction(invoice_id=invoice.id, version=version,
                    fields=fields.model_dump(), raw_text="\n".join(line["text"] for line in lines), tokens=tokens))
        self.db.add_all([ValidationIssue(invoice_id=invoice.id, **issue.model_dump()) for issue in issues])
        invoice.supplier_key = normalized(fields.supplier.value) if fields.supplier.value else None
        invoice.number_key = normalized(fields.invoice_number.value) if fields.invoice_number.value else None
        invoice.status = "requires_validation" if issues else "read"
        invoice.processing_error, invoice.updated_at = None, utc_now()
