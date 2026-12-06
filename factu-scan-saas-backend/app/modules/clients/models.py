from uuid import UUID

from sqlalchemy import ForeignKey, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, IdentityMixin


class ClientFolder(IdentityMixin, Base):
    __tablename__ = "client_folders"
    __table_args__ = (UniqueConstraint("id", "organization_id"),
                      UniqueConstraint("organization_id", "name_key"))

    organization_id: Mapped[UUID] = mapped_column(ForeignKey("organizations.id"), index=True)
    name: Mapped[str] = mapped_column(String(150))
    name_key: Mapped[str] = mapped_column(String(150))
