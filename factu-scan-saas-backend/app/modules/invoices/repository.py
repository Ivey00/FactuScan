from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.modules.invoices.models import Invoice, InvoiceExtraction, ValidationIssue
from app.processing.models import ProcessingJob


class InvoiceRepository:
    def __init__(self, db: Session):
        self.db = db

    def add(self, invoice: Invoice):
        self.db.add(invoice)
        self.db.flush()
        self.db.add(ProcessingJob(invoice_id=invoice.id))

    def get(self, organization_id: UUID, invoice_id: UUID):
        return self.db.scalar(select(Invoice).where(
            Invoice.organization_id == organization_id, Invoice.id == invoice_id, Invoice.deleted_at.is_(None)))

    def page(self, organization_id: UUID, folder_id: UUID | None, status: str | None,
             search: str, page: int, page_size: int):
        filters = [Invoice.organization_id == organization_id, Invoice.deleted_at.is_(None)]
        if folder_id:
            filters.append(Invoice.client_folder_id == folder_id)
        if status:
            filters.append(Invoice.status == status)
        if search:
            filters.append(Invoice.original_filename.ilike(f"%{search}%"))
        total = self.db.scalar(select(func.count()).select_from(Invoice).where(*filters))
        items = self.db.scalars(select(Invoice).where(*filters).order_by(
            Invoice.created_at.desc(), Invoice.id).offset((page - 1) * page_size).limit(page_size)).all()
        return items, total

    def extraction(self, invoice_id: UUID):
        return self.db.scalar(select(InvoiceExtraction).where(InvoiceExtraction.invoice_id == invoice_id))

    def duplicates(self, invoice, page, page_size):
        if not invoice.supplier_key or not invoice.number_key:
            return [], 0
        filters = [Invoice.organization_id == invoice.organization_id, Invoice.id != invoice.id, Invoice.deleted_at.is_(None),
                   Invoice.status != "rejected", Invoice.supplier_key == invoice.supplier_key,
                   Invoice.number_key == invoice.number_key]
        total = self.db.scalar(select(func.count()).select_from(Invoice).where(*filters))
        items = self.db.scalars(select(Invoice).where(*filters).order_by(Invoice.created_at, Invoice.id)
            .offset((page - 1) * page_size).limit(page_size)).all()
        return items, total

    def issues(self, invoice_id: UUID):
        return self.db.scalars(select(ValidationIssue).where(
            ValidationIssue.invoice_id == invoice_id).order_by(ValidationIssue.created_at)).all()

    def job(self, invoice_id: UUID, lock=False):
        statement = select(ProcessingJob).where(ProcessingJob.invoice_id == invoice_id)
        if lock:
            statement = statement.with_for_update()
        return self.db.scalar(statement)
