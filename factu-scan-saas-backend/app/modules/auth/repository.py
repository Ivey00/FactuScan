from datetime import datetime
from uuid import UUID

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.db.base import utc_now
from app.modules.auth.models import AuthSession
from app.modules.users.models import User


class AuthRepository:
    def __init__(self, db: Session):
        self.db = db

    def user_for_token(self, token_hash: str) -> User | None:
        return self.db.scalar(select(User).join(AuthSession).where(
            AuthSession.token_hash == token_hash,
            AuthSession.expires_at > utc_now(), User.is_active.is_(True),
        ))

    def revoke(self, token_hash: str) -> None:
        self.db.execute(delete(AuthSession).where(AuthSession.token_hash == token_hash))

    def create(self, user_id: UUID, token_hash: str, expires_at: datetime) -> None:
        self.db.add(AuthSession(user_id=user_id, token_hash=token_hash, expires_at=expires_at))
