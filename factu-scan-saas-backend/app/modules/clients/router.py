from fastapi import APIRouter
from uuid import UUID

from app.api.dependencies import CurrentOrganization, Database
from app.api.integration_access import ClientReadAccess
from app.modules.clients.schemas import ClientCreate, ClientView
from app.modules.clients.service import ClientService

router = APIRouter(prefix="/clients", tags=["Client folders"])


@router.get("", response_model=list[ClientView])
def list_clients(access: ClientReadAccess, db: Database):
    return ClientService(db).list(access.organization.id)


@router.post("", response_model=ClientView, status_code=201)
def create_client(data: ClientCreate, organization: CurrentOrganization, db: Database):
    return ClientService(db).create(organization.id, organization.role, data.name)


@router.patch("/{folder_id}", response_model=ClientView)
def rename_client(folder_id: UUID, data: ClientCreate, organization: CurrentOrganization, db: Database):
    return ClientService(db).rename(organization.id, organization.role, folder_id, data.name)


@router.delete("/{folder_id}", status_code=204)
def delete_client(folder_id: UUID, organization: CurrentOrganization, db: Database):
    ClientService(db).delete(organization.id, organization.role, folder_id)
