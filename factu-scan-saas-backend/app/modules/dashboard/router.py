from uuid import UUID

from fastapi import APIRouter

from app.api.dependencies import CurrentOrganization, Database
from app.modules.dashboard.schemas import DashboardStatistics, Period
from app.modules.dashboard.service import DashboardService

router = APIRouter(prefix="/dashboard", tags=["Dashboard"])


@router.get("/statistics", response_model=DashboardStatistics)
def statistics(organization: CurrentOrganization, db: Database, period: Period = "all",
               client_folder_id: UUID | None = None):
    return DashboardService(db).statistics(organization.id, period, client_folder_id)
