from datetime import datetime
from uuid import UUID

from sqlalchemy import (CheckConstraint, DateTime, ForeignKey, ForeignKeyConstraint,
                        Index, Integer, JSON, String, Text)
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, IdentityMixin, utc_now


class Invoice(IdentityMixin, Base):
    __tablename__ = "invoices"
    __table_args__ = (
        ForeignKeyConstraint(["client_folder_id", "organization_id"],
                             ["client_folders.id", "client_folders.organization_id"]),
        CheckConstraint("status IN ('pending', 'read', 'requires_validation', 'validated', 'failed', 'rejected')", name="valid_status"),
        CheckConstraint("page_count > 0", name="positive_pages"),
        Index("ix_invoices_duplicate", "organization_id", "supplier_key", "number_key"),
    )

    organization_id: Mapped[UUID] = mapped_column(ForeignKey("organizations.id"), index=True)
    client_folder_id: Mapped[UUID] = mapped_column(index=True)
    uploaded_by: Mapped[UUID] = mapped_column(ForeignKey("users.id"))
    original_filename: Mapped[str] = mapped_column(String(255))
    storage_key: Mapped[str] = mapped_column(String(255), unique=True)
    mime_type: Mapped[str] = mapped_column(String(64))
    page_count: Mapped[int] = mapped_column(Integer)
    status: Mapped[str] = mapped_column(String(32), default="pending", index=True)
    processing_error: Mapped[str | None] = mapped_column(Text)
    supplier_key: Mapped[str | None] = mapped_column(String(255))
    number_key: Mapped[str | None] = mapped_column(String(255))
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)
    revision: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    deleted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), index=True)
    deleted_by: Mapped[UUID | None] = mapped_column(ForeignKey("users.id"))
    __mapper_args__ = {"version_id_col": revision}


class InvoiceExtraction(IdentityMixin, Base):
    __tablename__ = "invoice_extractions"

    invoice_id: Mapped[UUID] = mapped_column(ForeignKey("invoices.id", ondelete="CASCADE"), unique=True)
    version: Mapped[str] = mapped_column(String(64))
    fields: Mapped[dict] = mapped_column(JSON)
    raw_text: Mapped[str] = mapped_column(Text)
    # OCR tokens retain page and bounding boxes for future correction-on-image UX.
    tokens: Mapped[list] = mapped_column(JSON)


class ValidationIssue(IdentityMixin, Base):
    __tablename__ = "invoice_validation_issues"

    invoice_id: Mapped[UUID] = mapped_column(ForeignKey("invoices.id", ondelete="CASCADE"), index=True)
    code: Mapped[str] = mapped_column(String(64))
    field: Mapped[str | None] = mapped_column(String(64))
    message: Mapped[str] = mapped_column(String(500))
