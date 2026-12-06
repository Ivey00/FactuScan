import re
from datetime import date, datetime
from decimal import Decimal
from typing import Any, Literal
from uuid import UUID

from pydantic import BaseModel, Field, field_validator, model_validator

from app.modules.invoices.schemas import InvoiceStatus, IssueView
from app.processing.normalization import money

ReviewField = Literal["supplier", "ice", "invoice_number", "invoice_date", "amount_ht", "amount_ttc", "currency", "vat"]
REVIEW_FIELDS = ["supplier", "ice", "invoice_number", "invoice_date", "amount_ht", "amount_ttc", "currency", "vat"]


def decimal_string(value: str | None) -> str | None:
    if value is None or not value.strip():
        return None
    if not re.fullmatch(r"[+-]?\d[\d\s,.]*", value.strip()):
        raise ValueError("Montant invalide")
    result = money(value)
    # Human input may use one decimal place; OCR's money() deliberately rejects
    # that ambiguous form, but an explicitly edited amount can be normalized.
    compact = re.sub(r"\s", "", value)
    if result is None and re.fullmatch(r"[+-]?\d+[.,]\d", compact):
        amount = Decimal(compact.replace(",", "."))
        if abs(amount) <= Decimal("1e15"):
            result = format(amount.quantize(Decimal("0.01")), "f")
    if result is None:
        raise ValueError("Montant invalide ou trop élevé")
    return result


class EditableVat(BaseModel):
    rate: str = Field(max_length=12)
    amount: str | None = Field(max_length=40)

    @field_validator("rate")
    @classmethod
    def rate_value(cls, value):
        if not re.fullmatch(r"\d{1,3}(?:[.,]\d{1,3})?", value.strip()):
            raise ValueError("Taux invalide")
        rate = Decimal(value.replace(",", "."))
        if not 0 <= rate <= 100:
            raise ValueError("Le taux doit être compris entre 0 et 100")
        return format(rate.normalize(), "f")

    @field_validator("amount")
    @classmethod
    def amount_value(cls, value):
        return decimal_string(value)


class EditableFields(BaseModel):
    supplier: str | None = Field(max_length=255)
    ice: str | None = Field(max_length=32)
    invoice_number: str | None = Field(max_length=255)
    invoice_date: str | None = Field(max_length=10)
    amount_ht: str | None = Field(max_length=40)
    amount_ttc: str | None = Field(max_length=40)
    currency: str | None = Field(max_length=3)
    vat: list[EditableVat] = Field(max_length=20)

    @field_validator("supplier", "ice", "invoice_number", "currency", "invoice_date", mode="before")
    @classmethod
    def trim(cls, value):
        return value.strip() or None if isinstance(value, str) else value

    @field_validator("amount_ht", "amount_ttc")
    @classmethod
    def amounts(cls, value):
        return decimal_string(value)

    @field_validator("currency")
    @classmethod
    def currency_code(cls, value):
        if value is not None and not re.fullmatch(r"[A-Za-z]{3}", value):
            raise ValueError("Devise : trois lettres attendues")
        return value.upper() if value else None

    @field_validator("invoice_date")
    @classmethod
    def iso_date(cls, value):
        return date.fromisoformat(value).isoformat() if value else None

    @model_validator(mode="after")
    def unique_vat_rates(self):
        if len({group.rate for group in self.vat}) != len(self.vat):
            raise ValueError("Chaque taux doit apparaître une seule fois")
        return self


class RevisionRequest(BaseModel):
    revision: int = Field(ge=1)


class CorrectionRequest(RevisionRequest):
    fields: EditableFields
    confirmed_fields: list[ReviewField] = Field(max_length=8)


class ReasonRequest(RevisionRequest):
    reason: str = Field(min_length=5, max_length=500)

    @field_validator("reason")
    @classmethod
    def meaningful_reason(cls, value):
        value = value.strip()
        if len(value) < 5:
            raise ValueError("Précisez le motif")
        return value


class ApprovalView(BaseModel):
    actor_name: str
    approved_at: datetime
    revision: int


class ReviewView(BaseModel):
    invoice_id: UUID
    revision: int
    status: InvoiceStatus
    fields: EditableFields
    confirmed_fields: list[ReviewField]
    issues: list[IssueView]
    approval: ApprovalView | None


class CorrectionView(BaseModel):
    field: str
    old_value: Any
    new_value: Any


class ReviewEventView(BaseModel):
    id: UUID
    action: str
    actor_name: str
    revision: int
    created_at: datetime
    reason: str | None
    changes: list[CorrectionView]


class ReviewHistory(BaseModel):
    items: list[ReviewEventView]
    total: int
    page: int
    page_size: int
