from uuid import UUID

from fastapi import APIRouter, Query

from app.api.dependencies import CurrentOrganization, CurrentUser, Database
from app.modules.api_keys.schemas import ApiKeyCreate, ApiKeyCreated, ApiKeyPage, ApiKeyView
from app.modules.api_keys.service import ApiKeyService

router = APIRouter(prefix="/api-keys", tags=["API key management (session only)"])


@router.get("", response_model=ApiKeyPage)
def page(organization: CurrentOrganization, user: CurrentUser, db: Database,
         page: int = Query(1, ge=1), page_size: int = Query(20, ge=1, le=100)):
    return ApiKeyService(db).page(organization.id, user.id, page, page_size)


@router.post("", response_model=ApiKeyCreated, status_code=201)
def create(data: ApiKeyCreate, organization: CurrentOrganization, user: CurrentUser, db: Database):
    return ApiKeyService(db).create(organization.id, user.id, data)


@router.post("/{key_id}/revoke", response_model=ApiKeyView)
def revoke(key_id: UUID, organization: CurrentOrganization, user: CurrentUser, db: Database):
    return ApiKeyService(db).revoke(organization.id, user.id, key_id)
