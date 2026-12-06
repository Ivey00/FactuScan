import re
import secrets
from datetime import timedelta

from sqlalchemy.orm import Session

from app.core.errors import DomainError
from app.core.security import hash_token
from app.db.base import utc_now
from app.modules.api_keys.models import ApiKey
from app.modules.api_keys.repository import ApiKeyRepository
from app.modules.api_keys.schemas import ApiKeyCreated, ApiKeyPage, ApiKeyView
from app.modules.organizations.service import OrganizationService
from app.modules.organizations.team_service import TeamService
from app.modules.users.models import User


class ApiKeyService:
    def __init__(self, db: Session):
        self.db, self.repository = db, ApiKeyRepository(db)
        self.team = TeamService(db)

    def view(self, key, creator_name):
        return ApiKeyView(id=key.id, name=key.name, prefix=key.prefix, scopes=key.scopes,
            created_by=key.created_by, creator_name=creator_name, created_at=key.created_at,
            expires_at=key.expires_at, revoked_at=key.revoked_at, last_used_at=key.last_used_at,
            use_count=key.use_count, status="revoked" if key.revoked_at else "expired" if key.expires_at <= utc_now() else "active")

    def page(self, organization_id, actor_id, page, size):
        self.team.authorize(organization_id, actor_id)
        rows, total = self.repository.page(organization_id, page, size)
        return ApiKeyPage(items=[self.view(key, name) for key, name in rows], total=total, page=page, page_size=size)

    def create(self, organization_id, actor_id, data):
        self.team.authorize(organization_id, actor_id)
        prefix = "fs_" + secrets.token_hex(6)
        secret = prefix + "_" + secrets.token_urlsafe(32)
        key = ApiKey(organization_id=organization_id, created_by=actor_id, name=data.name, prefix=prefix,
                     key_hash=hash_token(secret), scopes=data.scopes, expires_at=utc_now() + timedelta(days=data.expires_in_days))
        self.db.add(key)
        self.db.flush()
        self.team.repository.event(organization_id, actor_id, "api_key_created", {"key_id": str(key.id), "name": key.name, "scopes": key.scopes})
        self.db.commit()
        return ApiKeyCreated(key=self.view(key, self.db.get(User, actor_id).full_name), secret=secret)

    def revoke(self, organization_id, actor_id, key_id):
        self.team.authorize(organization_id, actor_id)
        key = self.repository.get(organization_id, key_id)
        if key is None:
            raise DomainError(404, "api_key_not_found", "Clé API introuvable.")
        if key.revoked_at is None:
            key.revoked_at, key.revoked_by = utc_now(), actor_id
            self.team.repository.event(organization_id, actor_id, "api_key_revoked", {"key_id": str(key.id), "name": key.name})
            self.db.commit()
        return self.view(key, self.db.get(User, key.created_by).full_name)

    def authenticate(self, secret, organization_id, scope):
        invalid = DomainError(401, "invalid_api_key", "Clé API invalide, expirée ou révoquée.")
        if not re.fullmatch(r"fs_[0-9a-f]{12}_[A-Za-z0-9_-]{43}", secret):
            raise invalid
        row = self.repository.authenticate(hash_token(secret))
        if row is None:
            raise invalid
        key, user = row
        if key.organization_id != organization_id:
            raise DomainError(404, "organization_not_found", "Organisation introuvable.")
        if scope not in key.scopes:
            raise DomainError(403, "api_key_scope", f"Cette clé ne permet pas cette action. Autorisation requise : {scope}.")
        if not self.repository.record_use(key.id):
            raise invalid
        # Count authenticated uses, including a subsequent domain/validation error.
        # No business changes have started at this dependency boundary.
        self.db.commit()
        return user, OrganizationService(self.db).get_for_user(user.id, organization_id)
