import hashlib
from typing import Literal

from sqlalchemy.orm import Session

from app.core.errors import DomainError
from app.modules.clients.repository import ClientRepository
from app.modules.exports.csv_format import COLUMNS, render_csv
from app.modules.exports.excel_format import render_excel
from app.modules.exports.models import ExportRecord
from app.modules.exports.repository import ExportRepository
from app.modules.exports.schemas import ExportPreview
from app.modules.organizations.repository import OrganizationRepository


class ExportService:
    def __init__(self, db: Session):
        self.db, self.repository = db, ExportRepository(db)

    def check_filters(self, organization_id, filters):
        if filters.uploaded_from and filters.uploaded_to and filters.uploaded_from > filters.uploaded_to:
            raise DomainError(422, "invalid_dates", "La date de début doit précéder la date de fin.")
        if filters.client_folder_id and not ClientRepository(self.db).get(organization_id, filters.client_folder_id):
            raise DomainError(404, "folder_not_found", "Dossier client introuvable.")

    def preview(self, organization_id, plan, filters):
        self.check_filters(organization_id, filters)
        eligible, excluded = self.repository.counts(organization_id, filters)
        return ExportPreview(eligible_count=eligible, excluded_count=excluded,
                             can_export=plan == "pro", plan=plan, columns=COLUMNS)

    def export(self, organization_id, actor_id, filters, file_format: Literal["csv", "xlsx"] = "csv"):
        self.check_filters(organization_id, filters)
        organization = OrganizationRepository(self.db).lock(organization_id)
        if organization.plan != "pro":
            raise DomainError(403, "pro_required", "Les exports Excel et CSV sont disponibles avec le plan Pro.")
        rows = self.repository.rows(organization_id, filters)
        if not rows:
            raise DomainError(409, "nothing_to_export", "Aucune facture validée ne correspond aux filtres.")
        if len(rows) > 10000:
            raise DomainError(413, "export_limit", "Limitez les filtres à 10 000 factures par export.")
        content = render_excel(rows) if file_format == "xlsx" else render_csv(rows)
        self.repository.record(ExportRecord(organization_id=organization_id, actor_id=actor_id,
            invoice_count=len(rows), filters={**filters.model_dump(mode="json"), "format": file_format},
            invoice_ids=[str(invoice.id) for invoice, *_ in rows], content_sha256=hashlib.sha256(content).hexdigest()))
        self.db.commit()
        return content
