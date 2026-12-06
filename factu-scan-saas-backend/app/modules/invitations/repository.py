from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.modules.invitations.models import Invitation
from app.modules.organizations.models import Organization
from app.db.base import utc_now


class InvitationRepository:
    def __init__(self, db: Session):
        self.db = db

    def by_email(self, organization_id, email):
        return self.db.scalar(select(Invitation).where(
            Invitation.organization_id == organization_id, Invitation.email == email))

    def by_token(self, token_hash):
        return self.db.scalar(select(Invitation).where(Invitation.token_hash == token_hash))

    def get(self, organization_id, invitation_id):
        return self.db.scalar(select(Invitation).where(
            Invitation.organization_id == organization_id, Invitation.id == invitation_id))

    def refresh_locked(self, invitation_id):
        return self.db.scalar(select(Invitation).where(Invitation.id == invitation_id)
                              .with_for_update().execution_options(populate_existing=True))

    def page(self, organization_id, page, size):
        filters = Invitation.organization_id == organization_id
        total = self.db.scalar(select(func.count()).select_from(Invitation).where(filters))
        rows = self.db.scalars(select(Invitation).where(filters).order_by(Invitation.sent_at.desc(), Invitation.id)
                               .offset((page - 1) * size).limit(size)).all()
        return rows, total

    def received(self, email, page, size):
        filters = [Invitation.email == email, Invitation.status == "pending", Invitation.expires_at > utc_now()]
        total = self.db.scalar(select(func.count()).select_from(Invitation).where(*filters))
        rows = self.db.execute(select(Invitation, Organization.name).join(Organization, Organization.id == Invitation.organization_id)
                               .where(*filters).order_by(Invitation.sent_at.desc(), Invitation.id)
                               .offset((page - 1) * size).limit(size)).all()
        return rows, total

    def for_recipient(self, invitation_id, email):
        return self.db.scalar(select(Invitation).where(Invitation.id == invitation_id, Invitation.email == email))


