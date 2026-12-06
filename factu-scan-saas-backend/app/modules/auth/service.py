import secrets
from datetime import timedelta

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.errors import DomainError
from app.core.security import hash_password, hash_token, verify_password
from app.db.base import utc_now
from app.modules.auth.repository import AuthRepository
from app.modules.auth.schemas import AuthView, LoginRequest, RegisterRequest, UserView
from app.modules.organizations.repository import OrganizationRepository
from app.modules.organizations.service import OrganizationService
from app.modules.users.models import User
from app.modules.users.repository import UserRepository


class AuthService:
    def __init__(self, db: Session):
        self.db = db
        self.users = UserRepository(db)
        self.sessions = AuthRepository(db)

    def view(self, user: User) -> AuthView:
        return AuthView(user=UserView.model_validate(user), organizations=
                        OrganizationService(self.db).list_for_user(user.id))

    def create_session(self, user: User) -> str:
        token = secrets.token_urlsafe(48)
        self.sessions.create(user.id, hash_token(token),
                             utc_now() + timedelta(hours=get_settings().session_hours))
        return token

    def register(self, data: RegisterRequest) -> tuple[AuthView, str]:
        if self.users.by_email(data.email):
            raise DomainError(409, "email_taken", "Cette adresse e-mail est déjà utilisée.")
        try:
            user = self.users.create(data.email, data.full_name, hash_password(data.password))
            OrganizationRepository(self.db).create_owned(data.organization_name, user.id)
            token = self.create_session(user)
            self.db.commit()
        except IntegrityError:
            self.db.rollback()
            raise DomainError(409, "registration_conflict", "Cette inscription existe déjà.") from None
        return self.view(user), token

    def login(self, data: LoginRequest) -> tuple[AuthView, str]:
        user = self.users.by_email(data.email)
        valid = verify_password(data.password, user.password_hash if user else None)
        if not valid or not user or not user.is_active:
            raise DomainError(401, "invalid_credentials", "Adresse e-mail ou mot de passe incorrect.")
        token = self.create_session(user)
        self.db.commit()
        return self.view(user), token

    def authenticate(self, token: str | None) -> User:
        user = self.sessions.user_for_token(hash_token(token)) if token else None
        if user is None:
            raise DomainError(401, "unauthenticated", "Veuillez vous connecter.")
        return user

    def logout(self, token: str | None) -> None:
        if token:
            self.sessions.revoke(hash_token(token))
            self.db.commit()
