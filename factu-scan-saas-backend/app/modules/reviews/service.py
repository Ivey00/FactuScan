from datetime import date
from decimal import Decimal
from uuid import UUID

from sqlalchemy.orm import Session

from app.core.errors import DomainError
from app.db.base import utc_now
from app.modules.invoices.schemas import ExtractedFields, InvoicePage, InvoiceView, IssueView
from app.modules.invoices.repository import InvoiceRepository
from app.modules.organizations.repository import OrganizationRepository
from app.modules.reviews.fields import apply_fields, editable
from app.modules.reviews.models import InvoiceApproval
from app.modules.reviews.repository import ReviewRepository
from app.modules.reviews.schemas import (ApprovalView, CorrectionRequest, CorrectionView,
    REVIEW_FIELDS, ReviewEventView, ReviewHistory, ReviewView)
from app.processing.normalization import normalized
from app.processing.repository import ProcessingRepository
from app.processing.validation import validate


class ReviewService:
    def __init__(self, db: Session):
        self.db, self.repository = db, ReviewRepository(db)

    def get_invoice(self, organization_id, invoice_id):
        invoice = self.repository.invoice(organization_id, invoice_id)
        if invoice is None:
            raise DomainError(404, "invoice_not_found", "Facture introuvable.")
        return invoice

    def locked(self, organization_id, invoice_id, revision):
        self.get_invoice(organization_id, invoice_id)
        self.repository.lock_job(invoice_id)
        OrganizationRepository(self.db).lock(organization_id)
        invoice = self.repository.invoice(organization_id, invoice_id, lock=True)
        if invoice is None:
            raise DomainError(404, "invoice_not_found", "Facture introuvable.")
        if invoice.revision != revision:
            raise DomainError(409, "stale_revision", "Cette facture a changé. Rechargez ses valeurs avant de continuer.")
        return invoice

    def require_editable(self, invoice):
        if invoice.status not in {"read", "requires_validation"}:
            raise DomainError(409, "review_unavailable", "La facture doit être lue et non validée pour être modifiée.")

    def fields(self, invoice_id):
        extraction = self.repository.extraction(invoice_id)
        if extraction is None:
            raise DomainError(409, "extraction_unavailable", "Le traitement doit être terminé avant la vérification.")
        return extraction, ExtractedFields.model_validate(extraction.fields)

    def view(self, organization_id, invoice_id):
        invoice = self.get_invoice(organization_id, invoice_id)
        _, fields = self.fields(invoice.id)
        state = self.repository.state(invoice.id)
        approval = self.repository.approval(invoice) if invoice.status == "validated" else None
        return ReviewView(invoice_id=invoice.id, revision=invoice.revision, status=invoice.status,
            fields=editable(fields), confirmed_fields=state.confirmed_fields if state else [],
            issues=[IssueView.model_validate(issue) for issue in InvoiceRepository(self.db).issues(invoice.id)],
            approval=ApprovalView(actor_name=approval[1], approved_at=approval[0].created_at,
                                  revision=approval[0].revision) if approval else None)

    def checks(self, invoice, fields, confirmed, require_all=False):
        issues = validate(fields, ProcessingRepository(self.db).duplicate(invoice, fields), confirmed_fields=set(confirmed))
        if require_all:
            issues.extend(IssueView(code="unconfirmed_field", field=name,
                message="Confirmez ce champ après comparaison avec le document original.")
                for name in REVIEW_FIELDS if name not in confirmed)
        return issues

    def refresh(self, invoice, fields, confirmed):
        issues = self.checks(invoice, fields, confirmed)
        self.repository.replace_issues(invoice.id, issues)
        invoice.supplier_key = normalized(fields.supplier.value) if fields.supplier.value else None
        invoice.number_key = normalized(fields.invoice_number.value) if fields.invoice_number.value else None
        invoice.status = "requires_validation" if issues else "read"
        invoice.updated_at = utc_now()
        self.db.flush()
        return issues

    def save(self, organization_id, invoice_id, actor_id, request: CorrectionRequest):
        invoice = self.locked(organization_id, invoice_id, request.revision)
        self.require_editable(invoice)
        extraction, original = self.fields(invoice.id)
        fields, changes = apply_fields(original, request.fields)
        state = self.repository.state(invoice.id, create=True)
        state.confirmed_fields = [name for name in REVIEW_FIELDS if name in request.confirmed_fields]
        extraction.fields = fields.model_dump()
        issues = self.refresh(invoice, fields, state.confirmed_fields)
        self.repository.add_event(invoice, actor_id, "correction" if changes else "confirmation",
            details={"confirmed_fields": state.confirmed_fields, "issues": [i.code for i in issues]}, changes=changes)
        self.db.commit()
        return self.view(organization_id, invoice_id)

    def recheck(self, organization_id, invoice_id, actor_id, revision):
        invoice = self.locked(organization_id, invoice_id, revision)
        self.require_editable(invoice)
        _, fields = self.fields(invoice.id)
        state = self.repository.state(invoice.id)
        issues = self.refresh(invoice, fields, state.confirmed_fields if state else [])
        self.repository.add_event(invoice, actor_id, "recheck", details={"issues": [i.code for i in issues]})
        self.db.commit()
        return self.view(organization_id, invoice_id)

    def approve(self, organization_id, invoice_id, actor_id, revision):
        invoice = self.locked(organization_id, invoice_id, revision)
        self.require_editable(invoice)
        _, fields = self.fields(invoice.id)
        state = self.repository.state(invoice.id)
        issues = self.checks(invoice, fields, state.confirmed_fields if state else [], require_all=True)
        self.repository.replace_issues(invoice.id, issues)
        invoice.status = "requires_validation" if issues else "validated"
        invoice.updated_at = utc_now()
        self.db.flush()
        if issues:
            self.repository.add_event(invoice, actor_id, "recheck", details={"validation_blocked": [i.code for i in issues]})
            self.db.commit()
            raise DomainError(409, "validation_blocked", "La validation est bloquée : vérifiez les contrôles et confirmez tous les champs.")
        self.repository.add_approval(InvoiceApproval(invoice_id=invoice.id, revision=invoice.revision,
            actor_id=actor_id, supplier=fields.supplier.value, ice=fields.ice.value,
            invoice_number=fields.invoice_number.value, invoice_date=date.fromisoformat(fields.invoice_date.value),
            amount_ht=Decimal(fields.amount_ht.value), amount_ttc=Decimal(fields.amount_ttc.value),
            amount_vat=sum(Decimal(v.amount.value) for v in fields.vat), currency=fields.currency.value,
            vat=[{"rate": v.rate, "amount": v.amount.value} for v in fields.vat]))
        self.repository.add_event(invoice, actor_id, "validation", details={"fields": fields.model_dump()})
        self.db.commit()
        return self.view(organization_id, invoice_id)

    def reject(self, organization_id, invoice_id, actor_id, revision, reason):
        invoice = self.locked(organization_id, invoice_id, revision)
        self.require_editable(invoice)
        invoice.status, invoice.updated_at = "rejected", utc_now()
        self.db.flush()
        self.repository.add_event(invoice, actor_id, "rejection", reason=reason)
        self.db.commit()
        return self.view(organization_id, invoice_id)

    def reopen(self, organization_id, invoice_id, actor_id, revision, reason):
        invoice = self.locked(organization_id, invoice_id, revision)
        if invoice.status not in {"validated", "rejected"}:
            raise DomainError(409, "not_closed", "Seule une facture validée ou écartée peut être rouverte.")
        _, fields = self.fields(invoice.id)
        self.repository.state(invoice.id, create=True).confirmed_fields = []
        self.refresh(invoice, fields, [])
        self.repository.add_event(invoice, actor_id, "reopen", reason=reason)
        self.db.commit()
        return self.view(organization_id, invoice_id)

    def history(self, organization_id, invoice_id, page, page_size):
        self.get_invoice(organization_id, invoice_id)
        rows, changes, total = self.repository.history(invoice_id, page, page_size)
        items = [ReviewEventView(id=event.id, action=event.action, actor_name=name,
            revision=event.revision, created_at=event.created_at, reason=event.reason,
            changes=[CorrectionView(field=c.field, old_value=c.old_value, new_value=c.new_value)
                     for c in changes if c.event_id == event.id]) for event, name in rows]
        return ReviewHistory(items=items, total=total, page=page, page_size=page_size)

    def queue(self, organization_id, folder_id, page, page_size):
        rows, total = self.repository.queue(organization_id, folder_id, page, page_size)
        return InvoicePage(items=[InvoiceView.model_validate(row) for row in rows], total=total,
                           page=page, page_size=page_size)
