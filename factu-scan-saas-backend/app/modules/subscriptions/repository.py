from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.modules.subscriptions.models import UsagePeriod


class UsageRepository:
    def __init__(self, db: Session):
        self.db = db

    def get(self, organization_id: UUID, month: str):
        return self.db.scalar(select(UsagePeriod).where(
            UsagePeriod.organization_id == organization_id, UsagePeriod.month == month))

    def add(self, organization_id: UUID, month: str, pages: int):
        period = self.get(organization_id, month)
        if period is None:
            period = UsagePeriod(organization_id=organization_id, month=month, pages=0)
            self.db.add(period)
        period.pages += pages
