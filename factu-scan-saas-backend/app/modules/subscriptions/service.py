from uuid import UUID

from sqlalchemy.orm import Session

from app.core.errors import DomainError
from app.db.base import utc_now
from app.modules.organizations.repository import OrganizationRepository
from app.modules.organizations.schemas import OrganizationView
from app.modules.subscriptions.repository import UsageRepository
from app.modules.subscriptions.schemas import UsageView


def page_limit(plan: str) -> int:
    return 2000 if plan == "pro" else 50


class SubscriptionService:
    def __init__(self, db: Session):
        self.db = db

    def activate_pro(self, access: OrganizationView) -> OrganizationView:
        if access.role != "owner":
            raise DomainError(403, "owner_required", "Seul le propriétaire peut activer le plan Pro.")
        organization = OrganizationRepository(self.db).lock(access.id)
        organization.plan = "pro"
        self.db.commit()
        return OrganizationView(id=organization.id, name=organization.name,
                                plan=organization.plan, role=access.role)


class UsageService:
    def __init__(self, db: Session):
        self.db, self.repository = db, UsageRepository(db)

    def view(self, organization_id: UUID, plan: str) -> UsageView:
        month = utc_now().strftime("%Y-%m")
        period = self.repository.get(organization_id, month)
        return UsageView(month=month, pages=period.pages if period else 0, limit=page_limit(plan))

    def reserve(self, organization_id: UUID, pages: int) -> None:
        organization = OrganizationRepository(self.db).lock(organization_id)
        usage = self.view(organization_id, organization.plan)
        if usage.pages + pages > usage.limit:
            raise DomainError(403, "page_quota", "Le quota mensuel de pages est atteint.")
        self.repository.add(organization_id, usage.month, pages)
