"""Audited metadata edits and workspace deletion, preserving original records."""
from pathlib import PurePosixPath

from sqlalchemy.orm import Session

from app.core.errors import DomainError
from app.db.base import utc_now
from app.modules.clients.repository import ClientRepository
from app.modules.invoices.service import InvoiceService
from app.modules.reviews.service import ReviewService


class InvoiceLifecycleService:
    def __init__(self, db: Session):
        self.db = db
        self.reviews = ReviewService(db)

    def update(self, organization_id, invoice_id, actor_id, request):
        invoice = self.reviews.locked(organization_id, invoice_id, request.revision)
        if invoice.status in {"pending", "validated"}:
            raise DomainError(409, "metadata_locked", "Attendez la fin du traitement ou rouvrez la facture validée avant de la modifier.")
        folder = ClientRepository(self.db).get(organization_id, request.client_folder_id)
        old_folder = ClientRepository(self.db).get(organization_id, invoice.client_folder_id)
        if not folder:
            raise DomainError(404, "folder_not_found", "Dossier client introuvable.")
        name = request.original_filename
        suffix = PurePosixPath(invoice.original_filename).suffix.lower()
        if not PurePosixPath(name).suffix:
            name += suffix
        allowed = {"application/pdf": {".pdf"}, "image/png": {".png"},
                   "image/jpeg": {".jpg", ".jpeg"}, "image/tiff": {".tif", ".tiff"}}
        if len(name) > 255 or PurePosixPath(name).suffix.lower() not in allowed[invoice.mime_type]:
            raise DomainError(422, "filename_extension", "Le nom doit conserver une extension compatible avec le document original.")
        before = {"original_filename": invoice.original_filename, "client_folder_id": str(invoice.client_folder_id)}
        invoice.original_filename, invoice.client_folder_id = name, request.client_folder_id
        invoice.updated_at = utc_now()
        self.db.flush()
        after = {"original_filename": name, "client_folder_id": str(invoice.client_folder_id)}
        self.reviews.repository.add_event(invoice, actor_id, "metadata_update", details={"before": before, "after": after},
            changes=[(key, {"value": before[key], **({"label": old_folder.name} if key == "client_folder_id" else {})},
                      {"value": after[key], **({"label": folder.name} if key == "client_folder_id" else {})})
                     for key in before if before[key] != after[key]])
        self.db.commit()
        return InvoiceService(self.db).detail(organization_id, invoice_id)

    def delete(self, organization_id, invoice_id, actor_id, revision, reason):
        invoice = self.reviews.locked(organization_id, invoice_id, revision)
        job = self.reviews.repository.lock_job(invoice.id)
        now = utc_now()
        invoice.deleted_at, invoice.deleted_by, invoice.updated_at = now, actor_id, now
        if job:
            # Invalidates even a worker currently doing OCR outside its DB lock.
            job.completed_at, job.lease_until, job.lease_token = now, None, None
        self.db.flush()
        self.reviews.repository.add_event(invoice, actor_id, "deletion", reason=reason,
            details={"original_filename": invoice.original_filename, "previous_status": invoice.status,
                     "client_folder_id": str(invoice.client_folder_id)})
        self.db.commit()
