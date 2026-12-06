from pydantic import BaseModel


class UsageView(BaseModel):
    month: str
    pages: int
    limit: int
