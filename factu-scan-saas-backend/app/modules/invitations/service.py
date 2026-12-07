import secrets
from datetime import timedelta

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.errors import DomainError
from app.core.security import hash_password, hash_token
from app.db.base import utc_now
from app.modules.auth.service import AuthService
from app.modules.invitations.delivery import local_delivery, send_invitation
from app.modules.invitations.models import Invitation
from app.modules.invitations.repository import InvitationRepository
from app.modules.invitations.schemas import (EmailDeliveryView, InvitationPage, InvitationPreview, InvitationView,
                                             ReceivedInvitation, ReceivedInvitationPage)
from app.modules.organizations.repository import OrganizationRepository
from app.modules.organizations.models import Organization
from app.modules.organizations.team_service import TeamService
from app.modules.users.repository import UserRepository


class InvitationService:
    def __init__(self, db: Session):
        self.db, self.repository = db, InvitationRepository(db)
        self.team, self.users = TeamService(db), UserRepository(db)

    def view(self, invitation):
        status = "expired" if invitation.status == "pending" and invitation.expires_at <= utc_now() else invitation.status
        return InvitationView(id=invitation.id, email=invitation.email, role=invitation.role,
                              status=status, expires_at=invitation.expires_at, sent_at=invitation.sent_at)

    def page(self, organization_id, actor_id, page, size):
        self.team.authorize(organization_id, actor_id)
        rows, total = self.repository.page(organization_id, page, size)
        return InvitationPage(items=[self.view(row) for row in rows], total=total, page=page, page_size=size)

    def require_seat(self, organization):
        if organization.plan == "free" and self.team.repository.count(organization.id) >= 1:
            raise DomainError(403, "member_limit", "Le plan Gratuit comprend un utilisateur. Le plan Pro est nécessaire pour inviter des collègues.")

    def delivery(self, organization_id, actor_id):
        self.team.authorize(organization_id, actor_id)
        local = local_delivery()
        transport = get_settings().email_transport
        mode = "disabled" if transport == "disabled" else "https" if transport == "resend" else "local" if local else "smtp"
        return EmailDeliveryView(mode=mode, local_inbox_url="http://localhost:8025" if local else None)

    def received(self, user, page, size):
        rows, total = self.repository.received(user.email, page, size)
        return ReceivedInvitationPage(items=[ReceivedInvitation(**self.view(invitation).model_dump(),
            organization_id=invitation.organization_id, organization_name=name) for invitation, name in rows],
            total=total, page=page, page_size=size)

    def accept_received(self, invitation_id, token, user):
        invitation = self.repository.for_recipient(invitation_id, user.email)
        if invitation is None:
            raise DomainError(404, "invitation_not_found", "Invitation introuvable.")
        organization = OrganizationRepository(self.db).lock(invitation.organization_id)
        invitation = self.repository.refresh_locked(invitation.id)
        if invitation.status != "pending" or invitation.expires_at <= utc_now():
            raise DomainError(410, "invitation_inactive", "Cette invitation n’est plus disponible.")
        # Registration alone does not prove ownership of an email address.
        # Preserve the emailed-token proof required by the existing join flow.
        if invitation.token_hash != hash_token(token):
            raise DomainError(404, "invitation_not_found", "Lien incorrect ou remplacé. Collez le dernier lien reçu par e-mail.")
        self.join(invitation, organization, user)
        self.db.commit()
        return AuthService(self.db).view(user)

    def send(self, organization_id, actor_id, data=None, invitation_id=None):
        organization, _ = self.team.authorize(organization_id, actor_id, data.role if data else None)
        if invitation_id:
            invitation = self.repository.get(organization_id, invitation_id)
            if not invitation:
                raise DomainError(404, "invitation_not_found", "Invitation introuvable.")
            self.team.authorize(organization_id, actor_id, invitation.role)
            email, role = invitation.email, invitation.role
        else:
            email, role = data.email, data.role
            invitation = self.repository.by_email(organization_id, email)
        self.require_seat(organization)
        user = self.users.by_email(email)
        if user and self.team.repository.membership(organization_id, user.id):
            raise DomainError(409, "already_member", "Cette personne est déjà membre de l’organisation.")
        if invitation and invitation.status == "pending" and (utc_now() - invitation.sent_at).total_seconds() < 60:
            raise DomainError(429, "invitation_cooldown", "Attendez une minute avant de renvoyer cette invitation.")
        if invitation and invitation.role == "admin":
            self.team.authorize(organization_id, actor_id, "admin")
        token, now = secrets.token_urlsafe(48), utc_now()
        if invitation is None:
            invitation = Invitation(organization_id=organization_id, email=email)
            self.db.add(invitation)
        invitation.role, invitation.status, invitation.token_hash = role, "pending", hash_token(token)
        invitation.sent_at, invitation.expires_at = now, now + timedelta(hours=get_settings().invitation_hours)
        invitation.invited_by, invitation.accepted_by, invitation.accepted_at = actor_id, None, None
        self.db.flush()
        # SMTP must accept the message before this invitation is committed.
        # A delivery failure rolls back token rotation and the new invitation.
        try:
            send_invitation(email, organization.name, role, token)
        except DomainError:
            self.db.rollback()
            raise
        self.team.repository.event(organization_id, actor_id, "invitation_sent", {"email": email, "role": role, "invitation_id": str(invitation.id)})
        self.db.commit()
        return self.view(invitation)

    def revoke(self, organization_id, actor_id, invitation_id):
        self.team.authorize(organization_id, actor_id)
        invitation = self.repository.get(organization_id, invitation_id)
        if not invitation:
            raise DomainError(404, "invitation_not_found", "Invitation introuvable.")
        self.team.authorize(organization_id, actor_id, invitation.role)
        if invitation.status == "accepted":
            raise DomainError(409, "invitation_accepted", "Cette invitation est déjà acceptée. Gérez son membre dans l’équipe.")
        invitation.status = "revoked"
        self.team.repository.event(organization_id, actor_id, "invitation_revoked", {"invitation_id": str(invitation.id), "email": invitation.email})
        self.db.commit()
        return self.view(invitation)

    def valid(self, token, lock=False):
        invitation = self.repository.by_token(hash_token(token))
        if invitation is None:
            raise DomainError(404, "invitation_not_found", "Invitation introuvable ou remplacée par un nouvel envoi.")
        organization = OrganizationRepository(self.db).lock(invitation.organization_id) if lock else self.db.get(Organization, invitation.organization_id)
        if lock:
            invitation = self.repository.refresh_locked(invitation.id)
            # Token may have rotated while waiting for the organization lock.
            if invitation.token_hash != hash_token(token):
                raise DomainError(404, "invitation_not_found", "Invitation remplacée par un nouvel envoi.")
        if invitation.status != "pending" or invitation.expires_at <= utc_now():
            raise DomainError(410, "invitation_inactive", "Cette invitation est expirée, révoquée ou déjà acceptée. Demandez un nouveau lien.")
        return invitation, organization

    def preview(self, token):
        invitation, organization = self.valid(token)
        return InvitationPreview(organization_id=organization.id, organization_name=organization.name,
            email=invitation.email, role=invitation.role, expires_at=invitation.expires_at)

    def join(self, invitation, organization, user):
        self.require_seat(organization)
        if self.team.repository.membership(organization.id, user.id):
            raise DomainError(409, "already_member", "Vous êtes déjà membre de cette organisation.")
        self.team.repository.add(organization.id, user.id, invitation.role)
        invitation.status, invitation.accepted_by, invitation.accepted_at = "accepted", user.id, utc_now()
        self.team.repository.event(organization.id, user.id, "invitation_accepted", {"invitation_id": str(invitation.id), "role": invitation.role})

    def accept(self, token, user):
        invitation, organization = self.valid(token, lock=True)
        if user.email != invitation.email:
            raise DomainError(403, "invitation_email", "Connectez-vous avec l’adresse e-mail destinataire de cette invitation.")
        self.join(invitation, organization, user)
        self.db.commit()
        return AuthService(self.db).view(user)

    def register(self, data):
        invitation, organization = self.valid(data.token, lock=True)
        self.require_seat(organization)
        if self.users.by_email(invitation.email):
            raise DomainError(409, "email_taken", "Cette adresse a déjà un compte. Utilisez Se connecter.")
        try:
            user = self.users.create(invitation.email, data.full_name, hash_password(data.password))
            self.join(invitation, organization, user)
            auth = AuthService(self.db)
            session_token = auth.create_session(user)
            self.db.commit()
        except IntegrityError:
            self.db.rollback()
            raise DomainError(409, "registration_conflict", "Cette adresse a déjà un compte. Utilisez Se connecter.") from None
        return auth.view(user), session_token

