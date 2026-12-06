from datetime import date
from decimal import Decimal
from uuid import UUID

from sqlalchemy import CheckConstraint, Date, ForeignKey, Integer, JSON, Numeric, String, UniqueConstraint, event
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, IdentityMixin


class ReviewState(IdentityMixin, Base):
    __tablename__ = "invoice_review_states"
    invoice_id: Mapped[UUID] = mapped_column(ForeignKey("invoices.id", ondelete="CASCADE"), unique=True)
    confirmed_fields: Mapped[list] = mapped_column(JSON, default=list)


class ReviewEvent(IdentityMixin, Base):
    __tablename__ = "invoice_review_events"
    __table_args__ = (CheckConstraint("action IN ('correction','confirmation','recheck','validation','reopen','rejection','reprocess','metadata_update','deletion')", name="valid_action"),)
    invoice_id: Mapped[UUID] = mapped_column(ForeignKey("invoices.id"), index=True)
    actor_id: Mapped[UUID] = mapped_column(ForeignKey("users.id"))
    action: Mapped[str] = mapped_column(String(32))
    revision: Mapped[int] = mapped_column(Integer)
    reason: Mapped[str | None] = mapped_column(String(500))
    details: Mapped[dict] = mapped_column(JSON, default=dict)


class InvoiceCorrection(IdentityMixin, Base):
    __tablename__ = "invoice_corrections"
    event_id: Mapped[UUID] = mapped_column(ForeignKey("invoice_review_events.id"), index=True)
    field: Mapped[str] = mapped_column(String(32))
    old_value: Mapped[dict | list | None] = mapped_column(JSON, nullable=True)
    new_value: Mapped[dict | list | None] = mapped_column(JSON, nullable=True)


class InvoiceApproval(IdentityMixin, Base):
    """Append-only typed snapshot; a reopened invoice keeps every old approval."""
    __tablename__ = "invoice_approvals"
    __table_args__ = (UniqueConstraint("invoice_id", "revision"),)
    invoice_id: Mapped[UUID] = mapped_column(ForeignKey("invoices.id"), index=True)
    revision: Mapped[int] = mapped_column(Integer)
    actor_id: Mapped[UUID] = mapped_column(ForeignKey("users.id"))
    supplier: Mapped[str] = mapped_column(String(255))
    ice: Mapped[str] = mapped_column(String(15))
    invoice_number: Mapped[str] = mapped_column(String(255))
    invoice_date: Mapped[date] = mapped_column(Date)
    amount_ht: Mapped[Decimal] = mapped_column(Numeric(18, 2))
    amount_vat: Mapped[Decimal] = mapped_column(Numeric(18, 2))
    amount_ttc: Mapped[Decimal] = mapped_column(Numeric(18, 2))
    currency: Mapped[str] = mapped_column(String(3))
    vat: Mapped[list] = mapped_column(JSON)


def immutable(mapper, connection, target):
    raise ValueError("Audit entries and approval snapshots are append-only")


for model in [ReviewEvent, InvoiceCorrection, InvoiceApproval]:
    event.listen(model, "before_update", immutable)
    event.listen(model, "before_delete", immutable)
