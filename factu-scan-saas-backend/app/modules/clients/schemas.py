from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator


class ClientCreate(BaseModel):
    name: str = Field(min_length=2, max_length=150)

    @field_validator("name")
    @classmethod
    def trim(cls, value: str) -> str:
        value = value.strip()
        if len(value) < 2:
            raise ValueError("Un nom de deux caractères minimum est nécessaire.")
        return value


class ClientView(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    organization_id: UUID
    name: str
    created_at: datetime
