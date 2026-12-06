"""Explicit opt-in routes for API keys; browser sessions keep existing access."""
from dataclasses import dataclass
from typing import Annotated
from uuid import UUID

from fastapi import Depends, Request
from fastapi.security import APIKeyCookie, HTTPAuthorizationCredentials, HTTPBearer

from app.api.dependencies import Database
from app.core.config import get_settings
from app.core.errors import DomainError
from app.modules.api_keys.schemas import ApiScope
from app.modules.api_keys.service import ApiKeyService
from app.modules.auth.service import AuthService
from app.modules.organizations.schemas import OrganizationView
from app.modules.organizations.service import OrganizationService
from app.modules.users.models import User

bearer = HTTPBearer(auto_error=False, scheme_name="FactuScanAPIKey", description="Bearer fs_…; scope and organization are enforced per route.")
cookie = APIKeyCookie(name=get_settings().session_cookie, auto_error=False, scheme_name="FactuScanSession")


@dataclass
class IntegrationAccess:
    user: User
    organization: OrganizationView


def require_scope(scope: ApiScope):
    def access(organization_id: UUID, request: Request, db: Database,
               credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)],
               session_token: Annotated[str | None, Depends(cookie)]):
        if request.headers.get("authorization") is not None:
            if credentials is None or credentials.scheme.lower() != "bearer":
                raise DomainError(401, "invalid_api_key", "Utilisez l’en-tête Authorization: Bearer suivi de la clé API.")
            user, organization = ApiKeyService(db).authenticate(credentials.credentials, organization_id, scope)
        else:
            user = AuthService(db).authenticate(session_token)
            organization = OrganizationService(db).get_for_user(user.id, organization_id)
        return IntegrationAccess(user, organization)
    return access


InvoiceReadAccess = Annotated[IntegrationAccess, Depends(require_scope("invoices:read"))]
InvoiceUploadAccess = Annotated[IntegrationAccess, Depends(require_scope("invoices:upload"))]
ClientReadAccess = Annotated[IntegrationAccess, Depends(require_scope("clients:read"))]
UsageReadAccess = Annotated[IntegrationAccess, Depends(require_scope("usage:read"))]
ExportReadAccess = Annotated[IntegrationAccess, Depends(require_scope("exports:read"))]
