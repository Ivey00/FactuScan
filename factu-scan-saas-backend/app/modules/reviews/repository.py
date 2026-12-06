from uuid import UUID

from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from app.modules.invoices.models import Invoice, InvoiceExtraction, ValidationIssue
from app.modules.reviews.models import InvoiceApproval, InvoiceCorrection, ReviewEvent, ReviewState
from app.modules.users.models import User
from app.processing.models import ProcessingJob


class ReviewRepository:
    def __init__(self, db: Session):
        self.db = db

    def invoice(self, organization_id: UUID, invoice_id: UUID, lock=False):
        statement = select(Invoice).where(Invoice.organization_id == organization_id, Invoice.id == invoice_id, Invoice.deleted_at.is_(None))
        if lock:
            statement = statement.with_for_update().execution_options(populate_existing=True)
        return self.db.scalar(statement)

    def lock_job(self, invoice_id):
        return self.db.scalar(select(ProcessingJob).where(ProcessingJob.invoice_id == invoice_id).with_for_update())

    def extraction(self, invoice_id):
        return self.db.scalar(select(InvoiceExtraction).where(InvoiceExtraction.invoice_id == invoice_id))

    def state(self, invoice_id, create=False):
        state = self.db.scalar(select(ReviewState).where(ReviewState.invoice_id == invoice_id))
        if state is None and create:
            state = ReviewState(invoice_id=invoice_id, confirmed_fields=[])
            self.db.add(state)
        return state

    def replace_issues(self, invoice_id, issues):
        self.db.execute(delete(ValidationIssue).where(ValidationIssue.invoice_id == invoice_id))
        self.db.add_all([ValidationIssue(invoice_id=invoice_id, **issue.model_dump()) for issue in issues])

    def add_event(self, invoice, actor_id, action, reason=None, details=None, changes=None):
        event = ReviewEvent(invoice_id=invoice.id, actor_id=actor_id, action=action,
            revision=invoice.revision, reason=reason, details=details or {})
        self.db.add(event)
        self.db.flush()
        for field, old, new in changes or []:
            self.db.add(InvoiceCorrection(event_id=event.id, field=field, old_value=old, new_value=new))
        return event

    def approval(self, invoice):
        return self.db.execute(select(InvoiceApproval, User.full_name).join(User, User.id == InvoiceApproval.actor_id).where(
            InvoiceApproval.invoice_id == invoice.id, InvoiceApproval.revision == invoice.revision)).first()

    def add_approval(self, approval):
        self.db.add(approval)

    def history(self, invoice_id, page, page_size):
        total = self.db.scalar(select(func.count()).select_from(ReviewEvent).where(ReviewEvent.invoice_id == invoice_id))
        rows = self.db.execute(select(ReviewEvent, User.full_name).join(User, User.id == ReviewEvent.actor_id).where(
            ReviewEvent.invoice_id == invoice_id).order_by(ReviewEvent.created_at.desc(), ReviewEvent.id.desc())
            .offset((page - 1) * page_size).limit(page_size)).all()
        event_ids = [event.id for event, _ in rows]
        changes = self.db.scalars(select(InvoiceCorrection).where(InvoiceCorrection.event_id.in_(event_ids))).all()
        return rows, changes, total

    def queue(self, organization_id, folder_id, page, page_size):
        filters = [Invoice.organization_id == organization_id, Invoice.deleted_at.is_(None), Invoice.status.in_(["read", "requires_validation"])]
        if folder_id:
            filters.append(Invoice.client_folder_id == folder_id)
        total = self.db.scalar(select(func.count()).select_from(Invoice).where(*filters))
        rows = self.db.scalars(select(Invoice).where(*filters).order_by(Invoice.created_at, Invoice.id)
            .offset((page - 1) * page_size).limit(page_size)).all()
        return rows, total
