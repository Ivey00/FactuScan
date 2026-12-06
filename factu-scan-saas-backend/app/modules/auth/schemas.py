from uuid import UUID

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator

from app.modules.organizations.schemas import OrganizationView


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=128)

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value: str) -> str:
        return value.lower()


class RegisterRequest(LoginRequest):
    full_name: str = Field(min_length=2, max_length=100)
    organization_name: str = Field(min_length=2, max_length=150)
    password: str = Field(min_length=10, max_length=128)

    @field_validator("full_name", "organization_name")
    @classmethod
    def trim_name(cls, value: str) -> str:
        value = value.strip()
        if len(value) < 2:
            raise ValueError("Au moins deux caractères sont nécessaires.")
        return value


class UserView(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    email: str
    full_name: str


class AuthView(BaseModel):
    user: UserView
    organizations: list[OrganizationView]
