from datetime import date
from uuid import UUID

from pydantic import BaseModel


class ExportFilters(BaseModel):
    client_folder_id: UUID | None = None
    uploaded_from: date | None = None
    uploaded_to: date | None = None


class ExportPreview(BaseModel):
    eligible_count: int
    excluded_count: int
    can_export: bool
    plan: str
    columns: list[str]
