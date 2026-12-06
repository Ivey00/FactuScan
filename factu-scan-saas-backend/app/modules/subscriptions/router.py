from fastapi import APIRouter

from app.api.dependencies import CurrentOrganization, Database
from app.api.integration_access import UsageReadAccess
from app.modules.subscriptions.schemas import UsageView
from app.modules.organizations.schemas import OrganizationView
from app.modules.subscriptions.service import SubscriptionService, UsageService

router = APIRouter(tags=["Usage"])


@router.post("/subscription/activate-pro", response_model=OrganizationView)
def activate_pro(organization: CurrentOrganization, db: Database):
    """Activate Pro immediately; payment collection is not implemented yet."""
    return SubscriptionService(db).activate_pro(organization)


@router.get("/usage", response_model=UsageView)
def usage(access: UsageReadAccess, db: Database):
    return UsageService(db).view(access.organization.id, access.organization.plan)
