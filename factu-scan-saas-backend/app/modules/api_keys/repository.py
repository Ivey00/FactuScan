from sqlalchemy import func, select, update
from sqlalchemy.orm import Session

from app.db.base import utc_now
from app.modules.api_keys.models import ApiKey
from app.modules.organizations.models import Membership
from app.modules.users.models import User


class ApiKeyRepository:
    def __init__(self, db: Session):
        self.db = db

    def page(self, organization_id, page, size):
        filters = ApiKey.organization_id == organization_id
        total = self.db.scalar(select(func.count()).select_from(ApiKey).where(filters))
        rows = self.db.execute(select(ApiKey, User.full_name).join(User, User.id == ApiKey.created_by)
            .where(filters).order_by(ApiKey.created_at.desc(), ApiKey.id).offset((page - 1) * size).limit(size)).all()
        return rows, total

    def get(self, organization_id, key_id):
        return self.db.scalar(select(ApiKey).where(ApiKey.organization_id == organization_id, ApiKey.id == key_id))

    def authenticate(self, key_hash):
        return self.db.execute(select(ApiKey, User).join(User, User.id == ApiKey.created_by).join(Membership,
            (Membership.user_id == User.id) & (Membership.organization_id == ApiKey.organization_id))
            .where(ApiKey.key_hash == key_hash, ApiKey.revoked_at.is_(None), ApiKey.expires_at > utc_now(),
                   User.is_active.is_(True), Membership.role.in_(["owner", "admin"]))).first()

    def record_use(self, key_id):
        now = utc_now()
        return self.db.execute(update(ApiKey).where(ApiKey.id == key_id, ApiKey.revoked_at.is_(None),
            ApiKey.expires_at > now).values(last_used_at=now, use_count=ApiKey.use_count + 1)).rowcount

    def revoke_for_creator(self, organization_id, user_id, actor_id):
        return self.db.execute(update(ApiKey).where(ApiKey.organization_id == organization_id,
            ApiKey.created_by == user_id, ApiKey.revoked_at.is_(None))
            .values(revoked_at=utc_now(), revoked_by=actor_id)).rowcount
