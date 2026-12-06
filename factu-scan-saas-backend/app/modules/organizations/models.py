from uuid import UUID

from sqlalchemy import CheckConstraint, ForeignKey, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, IdentityMixin


class Organization(IdentityMixin, Base):
    __tablename__ = "organizations"
    __table_args__ = (CheckConstraint("plan IN ('free', 'pro')", name="valid_plan"),)

    name: Mapped[str] = mapped_column(String(150))
    plan: Mapped[str] = mapped_column(String(16), default="free")
    owner_id: Mapped[UUID] = mapped_column(ForeignKey("users.id"), index=True)


class Membership(IdentityMixin, Base):
    __tablename__ = "memberships"
    __table_args__ = (
        UniqueConstraint("user_id", "organization_id"),
        CheckConstraint("role IN ('owner', 'admin', 'member')", name="valid_role"),
    )

    user_id: Mapped[UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    organization_id: Mapped[UUID] = mapped_column(
        ForeignKey("organizations.id", ondelete="CASCADE"), index=True
    )
    role: Mapped[str] = mapped_column(String(16))
