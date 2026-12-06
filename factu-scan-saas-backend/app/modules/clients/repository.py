from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.modules.clients.models import ClientFolder
from app.modules.invoices.models import Invoice


class ClientRepository:
    def __init__(self, db: Session):
        self.db = db

    def list(self, organization_id: UUID):
        return self.db.scalars(select(ClientFolder).where(
            ClientFolder.organization_id == organization_id).order_by(ClientFolder.name)).all()

    def get(self, organization_id: UUID, folder_id: UUID):
        return self.db.scalar(select(ClientFolder).where(
            ClientFolder.organization_id == organization_id, ClientFolder.id == folder_id))

    def count(self, organization_id: UUID) -> int:
        return self.db.scalar(select(func.count()).select_from(ClientFolder).where(
            ClientFolder.organization_id == organization_id))

    def create(self, organization_id: UUID, name: str):
        folder = ClientFolder(organization_id=organization_id, name=name, name_key=name.lower())
        self.db.add(folder)
        self.db.flush()
        return folder

    def rename(self, folder: ClientFolder, name: str):
        folder.name, folder.name_key = name, name.lower()
        self.db.flush()
        return folder

    def has_invoices(self, organization_id: UUID, folder_id: UUID):
        return self.db.scalar(select(Invoice.id).where(Invoice.organization_id == organization_id,
            Invoice.client_folder_id == folder_id).limit(1)) is not None

    def delete(self, folder: ClientFolder):
        self.db.delete(folder)
        self.db.flush()
