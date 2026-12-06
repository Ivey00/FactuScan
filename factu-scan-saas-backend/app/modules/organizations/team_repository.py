from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.modules.organizations.models import Membership
from app.modules.organizations.team_models import TeamEvent
from app.modules.organizations.team_schemas import MemberView
from app.modules.users.models import User


class TeamRepository:
    def __init__(self, db: Session):
        self.db = db

    def membership(self, organization_id, user_id):
        return self.db.scalar(select(Membership).where(
            Membership.organization_id == organization_id, Membership.user_id == user_id))

    def get(self, organization_id, membership_id):
        return self.db.scalar(select(Membership).where(
            Membership.organization_id == organization_id, Membership.id == membership_id))

    def list(self, organization_id):
        rows = self.db.execute(select(Membership, User).join(User, User.id == Membership.user_id).where(
            Membership.organization_id == organization_id).order_by(Membership.created_at, Membership.id)).all()
        return [MemberView(id=m.id, user_id=u.id, email=u.email, full_name=u.full_name,
                           role=m.role, joined_at=m.created_at) for m, u in rows]

    def add(self, organization_id, user_id, role):
        self.db.add(Membership(organization_id=organization_id, user_id=user_id, role=role))

    def count(self, organization_id):
        return self.db.scalar(select(func.count()).select_from(Membership).where(Membership.organization_id == organization_id))

    def event(self, organization_id, actor_id, action, details):
        self.db.add(TeamEvent(organization_id=organization_id, actor_id=actor_id, action=action, details=details))

