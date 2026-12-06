from uuid import UUID

from sqlalchemy import ForeignKey, Integer, JSON, String
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, IdentityMixin


class ExportRecord(IdentityMixin, Base):
    __tablename__ = "export_records"
    organization_id: Mapped[UUID] = mapped_column(ForeignKey("organizations.id"), index=True)
    actor_id: Mapped[UUID] = mapped_column(ForeignKey("users.id"))
    invoice_count: Mapped[int] = mapped_column(Integer)
    filters: Mapped[dict] = mapped_column(JSON)
    invoice_ids: Mapped[list] = mapped_column(JSON)
    content_sha256: Mapped[str] = mapped_column(String(64))
