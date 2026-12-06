from typing import Annotated
from uuid import UUID

from fastapi import Depends, Request
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.errors import DomainError
from app.db.session import get_db
from app.modules.auth.service import AuthService
from app.modules.users.models import User
from app.modules.organizations.schemas import OrganizationView
from app.modules.organizations.service import OrganizationService

Database = Annotated[Session, Depends(get_db)]


def current_user(request: Request, db: Database) -> User:
    if request.headers.get("authorization") is not None:
        raise DomainError(403, "session_required", "Cette action nécessite une session utilisateur. Les clés API sont réservées aux routes d’intégration autorisées.")
    return AuthService(db).authenticate(request.cookies.get(get_settings().session_cookie))


CurrentUser = Annotated[User, Depends(current_user)]


def current_organization(organization_id: UUID, user: CurrentUser, db: Database) -> OrganizationView:
    return OrganizationService(db).get_for_user(user.id, organization_id)


CurrentOrganization = Annotated[OrganizationView, Depends(current_organization)]
