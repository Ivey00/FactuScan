from uuid import UUID

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.errors import DomainError
from app.modules.clients.repository import ClientRepository
from app.modules.organizations.repository import OrganizationRepository


class ClientService:
    def __init__(self, db: Session):
        self.db, self.repository = db, ClientRepository(db)

    def list(self, organization_id: UUID):
        return self.repository.list(organization_id)

    def managed_folder(self, organization_id: UUID, role: str, folder_id: UUID):
        if role not in {"owner", "admin"}:
            raise DomainError(403, "role_required", "Seul un administrateur peut modifier les dossiers clients.")
        OrganizationRepository(self.db).lock(organization_id)
        folder = self.repository.get(organization_id, folder_id)
        if folder is None:
            raise DomainError(404, "folder_not_found", "Dossier client introuvable.")
        return folder

    def rename(self, organization_id: UUID, role: str, folder_id: UUID, name: str):
        folder = self.managed_folder(organization_id, role, folder_id)
        try:
            self.repository.rename(folder, name)
            self.db.commit()
            return folder
        except IntegrityError:
            self.db.rollback()
            raise DomainError(409, "folder_exists", "Ce dossier client existe déjà.") from None

    def delete(self, organization_id: UUID, role: str, folder_id: UUID):
        folder = self.managed_folder(organization_id, role, folder_id)
        if self.repository.has_invoices(organization_id, folder_id):
            raise DomainError(409, "folder_not_empty", "Ce dossier contient des factures. Sa suppression est bloquée pour conserver vos documents.")
        self.repository.delete(folder)
        self.db.commit()

    def create(self, organization_id: UUID, role: str, name: str):
        if role not in {"owner", "admin"}:
            raise DomainError(403, "role_required", "Seul un administrateur peut créer un dossier client.")
        organization = OrganizationRepository(self.db).lock(organization_id)
        # Product decision: Free includes one client folder; Pro has multiple.
        if organization.plan == "free" and self.repository.count(organization_id) >= 1:
            raise DomainError(403, "folder_limit", "Le plan Gratuit comprend un dossier client.")
        try:
            folder = self.repository.create(organization_id, name)
            self.db.commit()
            return folder
        except IntegrityError:
            self.db.rollback()
            raise DomainError(409, "folder_exists", "Ce dossier client existe déjà.") from None
