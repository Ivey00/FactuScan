from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator

InvoiceStatus = Literal["pending", "read", "requires_validation", "validated", "failed", "rejected"]


class ExtractedField(BaseModel):
    value: str | None
    confidence: float = Field(ge=0, le=1)
    # Additive metadata; old persisted fields still deserialize without modification.
    source: Literal["ocr", "pdf_text", "inferred", "human", "unknown"] = "unknown"
    evidence: str | None = None


class VatGroup(BaseModel):
    rate: str
    amount: ExtractedField


class ExtractedFields(BaseModel):
    supplier: ExtractedField
    ice: ExtractedField
    invoice_number: ExtractedField
    invoice_date: ExtractedField
    amount_ht: ExtractedField
    amount_ttc: ExtractedField
    currency: ExtractedField
    vat: list[VatGroup]


class ExtractionView(BaseModel):
    version: str
    fields: ExtractedFields
    raw_text: str


class IssueView(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    code: str
    field: str | None
    message: str


class InvoiceView(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    organization_id: UUID
    client_folder_id: UUID
    original_filename: str
    mime_type: str
    page_count: int
    status: InvoiceStatus
    processing_error: str | None
    created_at: datetime
    updated_at: datetime
    revision: int


class InvoiceDetail(InvoiceView):
    extraction: ExtractionView | None
    issues: list[IssueView]
    attempts: int
    processing: bool


class InvoicePage(BaseModel):
    items: list[InvoiceView]
    total: int
    page: int
    page_size: int


class InvoiceUpdateRequest(BaseModel):
    revision: int = Field(ge=1)
    original_filename: str = Field(min_length=1, max_length=255)
    client_folder_id: UUID

    @field_validator("original_filename")
    @classmethod
    def clean_filename(cls, value):
        value = value.strip()
        if not value or value in {".", ".."} or any(char in value for char in '/\\') or any(ord(char) < 32 for char in value):
            raise ValueError("Indiquez un nom de document sans chemin")
        return value
