from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, EmailStr, Field, field_validator


class InvitationCreate(BaseModel):
    email: EmailStr
    role: Literal["admin", "member"] = "member"

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value):
        return value.lower()


class InvitationView(BaseModel):
    id: UUID
    email: str
    role: Literal["admin", "member"]
    status: Literal["pending", "accepted", "revoked", "expired"]
    expires_at: datetime
    sent_at: datetime


class InvitationPage(BaseModel):
    items: list[InvitationView]
    total: int
    page: int
    page_size: int


class InvitationToken(BaseModel):
    token: str = Field(min_length=32, max_length=200)


class InvitationPreview(BaseModel):
    organization_id: UUID
    organization_name: str
    email: str
    role: Literal["admin", "member"]
    expires_at: datetime


class InvitationRegister(InvitationToken):
    full_name: str = Field(min_length=2, max_length=100)
    password: str = Field(min_length=10, max_length=128)

    @field_validator("full_name")
    @classmethod
    def trim_name(cls, value):
        value = value.strip()
        if len(value) < 2:
            raise ValueError("Au moins deux caractères sont nécessaires.")
        return value


class EmailDeliveryView(BaseModel):
    mode: Literal["local", "smtp", "https", "disabled"]
    local_inbox_url: str | None


class ReceivedInvitation(InvitationView):
    organization_id: UUID
    organization_name: str


class ReceivedInvitationPage(BaseModel):
    items: list[ReceivedInvitation]
    total: int
    page: int
    page_size: int

