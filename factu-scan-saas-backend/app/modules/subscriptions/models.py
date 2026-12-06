from uuid import UUID

from sqlalchemy import CheckConstraint, ForeignKey, Integer, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, IdentityMixin


class UsagePeriod(IdentityMixin, Base):
    __tablename__ = "usage_periods"
    __table_args__ = (UniqueConstraint("organization_id", "month"),
                      CheckConstraint("pages >= 0", name="nonnegative_pages"))

    organization_id: Mapped[UUID] = mapped_column(ForeignKey("organizations.id"), index=True)
    month: Mapped[str] = mapped_column(String(7))
    pages: Mapped[int] = mapped_column(Integer, default=0)
