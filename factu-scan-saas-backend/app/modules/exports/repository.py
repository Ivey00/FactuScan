from datetime import datetime, time, timezone

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.modules.clients.models import ClientFolder
from app.modules.exports.models import ExportRecord
from app.modules.invoices.models import Invoice
from app.modules.reviews.models import InvoiceApproval
from app.modules.users.models import User


class ExportRepository:
    def __init__(self, db: Session):
        self.db = db

    def filters(self, organization_id, filters):
        clauses = [Invoice.organization_id == organization_id, Invoice.deleted_at.is_(None)]
        if filters.client_folder_id:
            clauses.append(Invoice.client_folder_id == filters.client_folder_id)
        if filters.uploaded_from:
            clauses.append(Invoice.created_at >= datetime.combine(filters.uploaded_from, time.min, tzinfo=timezone.utc))
        if filters.uploaded_to:
            clauses.append(Invoice.created_at <= datetime.combine(filters.uploaded_to, time.max, tzinfo=timezone.utc))
        return clauses

    def snapshot_condition(self):
        return (InvoiceApproval.invoice_id == Invoice.id) & (InvoiceApproval.revision == Invoice.revision)

    def counts(self, organization_id, filters):
        clauses = self.filters(organization_id, filters)
        total = self.db.scalar(select(func.count()).select_from(Invoice).where(*clauses))
        eligible = self.db.scalar(select(func.count()).select_from(Invoice).join(
            InvoiceApproval, self.snapshot_condition()).where(*clauses, Invoice.status == "validated"))
        return eligible, total - eligible

    def rows(self, organization_id, filters):
        return self.db.execute(select(Invoice, InvoiceApproval, ClientFolder.name, User.full_name)
            .join(InvoiceApproval, self.snapshot_condition()).join(ClientFolder, Invoice.client_folder_id == ClientFolder.id)
            .join(User, User.id == InvoiceApproval.actor_id)
            .where(*self.filters(organization_id, filters), Invoice.status == "validated")
            .order_by(InvoiceApproval.invoice_date, Invoice.id).limit(10001)).all()

    def record(self, record: ExportRecord):
        self.db.add(record)
