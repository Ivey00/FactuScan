from typing import Literal
from uuid import UUID

from pydantic import BaseModel


class OrganizationView(BaseModel):
    id: UUID
    name: str
    plan: Literal["free", "pro"]
    role: Literal["owner", "admin", "member"]
