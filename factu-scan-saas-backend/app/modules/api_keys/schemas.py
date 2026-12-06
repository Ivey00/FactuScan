from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, Field, field_validator

ApiScope = Literal["invoices:read", "invoices:upload", "clients:read", "usage:read", "exports:read"]


class ApiKeyCreate(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    scopes: list[ApiScope] = Field(min_length=1, max_length=5)
    expires_in_days: int = Field(default=90, ge=1, le=365)

    @field_validator("name")
    @classmethod
    def trim_name(cls, value):
        value = value.strip()
        if not value:
            raise ValueError("Indiquez un nom pour cette clé.")
        return value

    @field_validator("scopes")
    @classmethod
    def unique_scopes(cls, value):
        return sorted(set(value))


class ApiKeyView(BaseModel):
    id: UUID
    name: str
    prefix: str
    scopes: list[ApiScope]
    created_by: UUID
    creator_name: str
    created_at: datetime
    expires_at: datetime
    revoked_at: datetime | None
    last_used_at: datetime | None
    use_count: int
    status: Literal["active", "expired", "revoked"]


class ApiKeyCreated(BaseModel):
    key: ApiKeyView
    secret: str


class ApiKeyPage(BaseModel):
    items: list[ApiKeyView]
    total: int
    page: int
    page_size: int
