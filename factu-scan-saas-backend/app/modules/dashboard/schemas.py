from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel

Period = Literal["all", "30d", "90d", "365d"]


class CurrencyTotal(BaseModel):
    currency: str
    total_ttc: str
    average_ttc: str
    invoice_count: int


class MonthlyActivity(BaseModel):
    month: str
    invoices: int
    validated: int


class ClientActivity(BaseModel):
    id: UUID
    name: str
    invoices: int
    validated: int


class SupplierActivity(BaseModel):
    name: str
    client_id: UUID
    client_name: str
    invoices: int
    validated: int


class DashboardStatistics(BaseModel):
    period: Period
    generated_at: datetime
    total_invoices: int
    status_counts: dict[str, int]
    client_count: int
    supplier_count: int
    validated_amounts: list[CurrencyTotal]
    invoices_outside_ttc: int
    monthly: list[MonthlyActivity]
    client_activity: list[ClientActivity]
    suppliers: list[SupplierActivity]
