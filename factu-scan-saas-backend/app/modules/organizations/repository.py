from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.modules.organizations.models import Membership, Organization


class OrganizationRepository:
    def __init__(self, db: Session):
        self.db = db

    def create_owned(self, name: str, owner_id: UUID) -> Organization:
        organization = Organization(name=name, owner_id=owner_id, plan="free")
        self.db.add(organization)
        self.db.flush()
        self.db.add(Membership(user_id=owner_id, organization_id=organization.id, role="owner"))
        return organization

    def for_user(self, user_id: UUID, organization_id: UUID | None = None):
        statement = select(Organization, Membership.role).join(
            Membership, Membership.organization_id == Organization.id
        ).where(Membership.user_id == user_id)
        if organization_id is not None:
            statement = statement.where(Organization.id == organization_id)
        return self.db.execute(statement.order_by(Organization.created_at)).all()

    def lock(self, organization_id: UUID) -> Organization:
        return self.db.scalar(select(Organization).where(
            Organization.id == organization_id).with_for_update().execution_options(populate_existing=True))
