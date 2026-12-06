from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel


class MemberView(BaseModel):
    id: UUID
    user_id: UUID
    email: str
    full_name: str
    role: Literal["owner", "admin", "member"]
    joined_at: datetime


class TeamView(BaseModel):
    members: list[MemberView]
    member_limit: int | None


class MemberRoleRequest(BaseModel):
    role: Literal["admin", "member"]

