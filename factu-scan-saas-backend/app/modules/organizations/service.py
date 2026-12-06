from uuid import UUID

from sqlalchemy.orm import Session

from app.core.errors import DomainError
from app.modules.organizations.repository import OrganizationRepository
from app.modules.organizations.schemas import OrganizationView


class OrganizationService:
    def __init__(self, db: Session):
        self.repository = OrganizationRepository(db)

    def list_for_user(self, user_id: UUID) -> list[OrganizationView]:
        return [OrganizationView(id=o.id, name=o.name, plan=o.plan, role=role)
                for o, role in self.repository.for_user(user_id)]

    def get_for_user(self, user_id: UUID, organization_id: UUID) -> OrganizationView:
        rows = self.repository.for_user(user_id, organization_id)
        if not rows:
            raise DomainError(404, "organization_not_found", "Organisation introuvable.")
        organization, role = rows[0]
        return OrganizationView(
            id=organization.id, name=organization.name, plan=organization.plan, role=role
        )
