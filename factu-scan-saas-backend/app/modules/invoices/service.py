from pathlib import PurePosixPath
from uuid import UUID, uuid4

from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.errors import DomainError
from app.db.base import utc_now
from app.modules.clients.repository import ClientRepository
from app.modules.invoices.models import Invoice
from app.modules.invoices.repository import InvoiceRepository
from app.modules.invoices.schemas import ExtractionView, InvoiceDetail, InvoicePage, InvoiceView, IssueView
from app.modules.subscriptions.service import UsageService
from app.processing.documents import inspect_document
from app.storage.factory import get_storage


class InvoiceService:
    def __init__(self, db: Session):
        self.db, self.repository, self.storage = db, InvoiceRepository(db), get_storage(db)

    def get(self, organization_id: UUID, invoice_id: UUID) -> Invoice:
        invoice = self.repository.get(organization_id, invoice_id)
        if invoice is None:
            raise DomainError(404, "invoice_not_found", "Facture introuvable.")
        return invoice

    def page(self, organization_id: UUID, folder_id, status, search, page, page_size):
        items, total = self.repository.page(organization_id, folder_id, status, search, page, page_size)
        return InvoicePage(items=[InvoiceView.model_validate(item) for item in items], total=total,
                           page=page, page_size=page_size)

    def upload(self, organization_id: UUID, user_id: UUID, folder_id: UUID,
               filename: str, content_type: str | None, data: bytes):
        if len(data) > get_settings().max_upload_mb * 1024 * 1024:
            raise DomainError(413, "file_size", "Le fichier dépasse la taille autorisée.")
        if not ClientRepository(self.db).get(organization_id, folder_id):
            raise DomainError(404, "folder_not_found", "Dossier client introuvable.")
        info = inspect_document(data, content_type)
        invoice_id = uuid4()
        key = f"{organization_id}/{invoice_id}.{info.extension}"
        invoice = Invoice(id=invoice_id, organization_id=organization_id, uploaded_by=user_id,
                          client_folder_id=folder_id, storage_key=key, mime_type=info.mime,
                          original_filename=PurePosixPath(filename.replace('\\', '/')).name[:255] or "facture",
                          page_count=info.pages)
        saved = False
        try:
            UsageService(self.db).reserve(organization_id, info.pages)
            # Recheck after taking the organization lock: a concurrent empty-folder
            # deletion may have completed since the initial fast validation.
            if not ClientRepository(self.db).get(organization_id, folder_id):
                raise DomainError(404, "folder_not_found", "Dossier client introuvable.")
            self.storage.save(key, data)
            saved = True
            self.repository.add(invoice)
            self.db.commit()
        except Exception:
            self.db.rollback()
            if saved:
                self.storage.remove(key)
            raise
        return invoice

    def detail(self, organization_id: UUID, invoice_id: UUID) -> InvoiceDetail:
        invoice = self.get(organization_id, invoice_id)
        extraction = self.repository.extraction(invoice.id)
        job = self.repository.job(invoice.id)
        return InvoiceDetail(**InvoiceView.model_validate(invoice).model_dump(),
            extraction=ExtractionView(version=extraction.version, fields=extraction.fields,
                                      raw_text=extraction.raw_text) if extraction else None,
            issues=[IssueView.model_validate(issue) for issue in self.repository.issues(invoice.id)],
            attempts=job.attempts if job else 0,
            processing=bool(job and job.lease_until and job.lease_until > utc_now() and not job.completed_at))

    def duplicates(self, organization_id: UUID, invoice_id: UUID, page, page_size):
        invoice = self.get(organization_id, invoice_id)
        items, total = self.repository.duplicates(invoice, page, page_size)
        return InvoicePage(items=[InvoiceView.model_validate(item) for item in items], total=total,
                           page=page, page_size=page_size)

    def retry(self, organization_id: UUID, invoice_id: UUID, actor_id=None):
        return self.queue_again(organization_id, invoice_id, failed_only=True, actor_id=actor_id)

    def reprocess(self, organization_id: UUID, invoice_id: UUID, actor_id=None):
        return self.queue_again(organization_id, invoice_id, failed_only=False, actor_id=actor_id)

    def queue_again(self, organization_id: UUID, invoice_id: UUID, failed_only: bool, actor_id=None):
        invoice = self.get(organization_id, invoice_id)
        job = self.repository.job(invoice.id, lock=True)
        from app.modules.organizations.repository import OrganizationRepository
        from app.modules.reviews.repository import ReviewRepository
        OrganizationRepository(self.db).lock(organization_id)
        self.db.refresh(invoice)
        if invoice.deleted_at is not None:
            raise DomainError(404, "invoice_not_found", "Facture introuvable.")
        if failed_only and invoice.status != "failed":
            raise DomainError(409, "not_failed", "Seul un traitement échoué peut être relancé.")
        if not failed_only and invoice.status not in {"failed", "read", "requires_validation"}:
            raise DomainError(409, "not_reprocessable", "Une lecture est déjà en cours ou cette facture est validée.")
        job.attempts, job.completed_at, job.lease_until, job.lease_token = 0, None, None, None
        job.next_dispatch_at = utc_now()
        invoice.status, invoice.processing_error, invoice.updated_at = "pending", None, utc_now()
        reviews = ReviewRepository(self.db)
        state = reviews.state(invoice.id)
        if state:
            state.confirmed_fields = []
        self.db.flush()
        reviews.add_event(invoice, actor_id or invoice.uploaded_by, "reprocess")
        self.db.commit()
        return self.detail(organization_id, invoice_id)
