import logging
from datetime import timedelta
from uuid import UUID

from app.db.base import utc_now
from app.db.session import SessionFactory
from app.modules.organizations.repository import OrganizationRepository
from app.processing.documents import document_images
from app.processing.extractor import extract
from app.processing.ocr import read_page
from app.processing.pdf_text import reliable_pdf_pages
from app.processing.repository import ProcessingRepository
from app.processing.validation import validate
from app.storage.factory import get_storage
from app.ml.confidence import apply_confidence
from app.processing.reconciliation import reconcile_amounts

logger = logging.getLogger(__name__)


def process_invoice(invoice_id: UUID, session_factory=SessionFactory):
    with session_factory() as db:
        repository = ProcessingRepository(db)
        claim = repository.claim(invoice_id)
        db.commit()
        if claim is None:
            return
        invoice, token = claim
        storage, path = get_storage(db), None
        try:
            lines, tokens = [], []
            path = storage.path(invoice.storage_key)
            try:
                direct = reliable_pdf_pages(path) if invoice.mime_type == "application/pdf" else {}
            except (ValueError, OSError, RuntimeError):
                logger.warning("Embedded text unavailable; using OCR for invoice %s", invoice_id)
                direct = {}
            missing = set(range(1, invoice.page_count + 1)) - direct.keys()
            images = document_images(path, invoice.mime_type, page_numbers=missing)
            try:
                for page in range(1, invoice.page_count + 1):
                    if page in direct:
                        page_lines, page_tokens = direct[page]
                    else:
                        with next(images) as image:
                            page_lines, page_tokens = read_page(image, page)
                    lines.extend(page_lines)
                    tokens.extend(page_tokens)
            finally:
                images.close()
            fields = extract(lines)
            model_version = apply_confidence(fields, lines)
            reconcile_amounts(fields)
            job = repository.locked_job(invoice_id)
            if job.lease_token != token or job.completed_at:
                db.rollback()
                return
            OrganizationRepository(db).lock(invoice.organization_id)
            issues = validate(fields, repository.duplicate(invoice, fields))
            repository.save_result(invoice, fields, lines, tokens, issues,
                version="layout-context-v6" + ("+" + model_version if model_version else ""))
            job.completed_at, job.lease_until = utc_now(), None
            db.commit()
        except Exception:
            logger.exception("Invoice processing failed: %s", invoice_id)
            db.rollback()
            job = repository.locked_job(invoice_id)
            if job.lease_token != token or job.completed_at:
                db.rollback()
                return
            terminal = job.attempts >= 3
            invoice.status = "failed" if terminal else "pending"
            invoice.processing_error = ("Lecture OCR impossible. Vérifiez le document et la disponibilité de Tesseract français."
                                        + (" Vous pouvez relancer le traitement." if terminal else " Nouvelle tentative programmée."))
            invoice.updated_at = utc_now()
            job.lease_until, job.lease_token = None, None
            job.next_dispatch_at = utc_now() + timedelta(seconds=10 * job.attempts)
            job.completed_at = utc_now() if terminal else None
            db.commit()
        finally:
            if path is not None:
                storage.release(path)
