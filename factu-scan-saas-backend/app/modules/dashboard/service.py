"""Read-only, tenant-scoped aggregates. Money comes only from current approvals."""
from datetime import datetime, timedelta, timezone
from decimal import Decimal, ROUND_HALF_UP

from sqlalchemy import and_, case, func, select

from app.core.errors import DomainError
from app.modules.clients.models import ClientFolder
from app.modules.clients.repository import ClientRepository
from app.modules.dashboard.schemas import DashboardStatistics
from app.modules.invoices.models import Invoice, InvoiceExtraction
from app.modules.reviews.models import InvoiceApproval

STATUSES = ("pending", "read", "requires_validation", "validated", "failed", "rejected")


def month_start(value):
    return value.replace(day=1, hour=0, minute=0, second=0, microsecond=0)


def shift_month(value, count):
    ordinal = value.year * 12 + value.month - 1 + count
    return value.replace(year=ordinal // 12, month=ordinal % 12 + 1)


def money(value):
    return format(Decimal(value).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP), ".2f")


class DashboardService:
    def __init__(self, db):
        self.db = db

    def statistics(self, organization_id, period="all", client_folder_id=None):
        if client_folder_id and not ClientRepository(self.db).get(organization_id, client_folder_id):
            raise DomainError(404, "folder_not_found", "Dossier client introuvable.")
        now = datetime.now(timezone.utc)
        since = None if period == "all" else (now - timedelta(days=int(period[:-1]) - 1)).replace(
            hour=0, minute=0, second=0, microsecond=0)
        clauses = [Invoice.organization_id == organization_id, Invoice.deleted_at.is_(None)]
        if client_folder_id:
            clauses.append(Invoice.client_folder_id == client_folder_id)
        if since:
            clauses.append(Invoice.created_at >= since)
        # One scoped relation is reused by all aggregates; never paginate and sum in the browser.
        scope = select(Invoice.id, Invoice.status, Invoice.client_folder_id, Invoice.created_at,
                       Invoice.revision).where(*clauses).cte("dashboard_invoices")
        counts = dict(self.db.execute(select(scope.c.status, func.count()).group_by(scope.c.status)).all())
        status_counts = {status: counts.get(status, 0) for status in STATUSES}
        total = sum(status_counts.values())
        current_approval = and_(InvoiceApproval.invoice_id == scope.c.id,
                                InvoiceApproval.revision == scope.c.revision,
                                scope.c.status == "validated")
        amounts = self.db.execute(select(InvoiceApproval.currency, func.sum(InvoiceApproval.amount_ttc),
            func.count()).select_from(scope).join(InvoiceApproval, current_approval)
            .group_by(InvoiceApproval.currency).order_by(InvoiceApproval.currency)).all()
        totals = [dict(currency=currency, total_ttc=money(amount), average_ttc=money(amount / count),
                       invoice_count=count) for currency, amount, count in amounts]

        folders = [ClientFolder.organization_id == organization_id]
        if client_folder_id:
            folders.append(ClientFolder.id == client_folder_id)
        client_count = self.db.scalar(select(func.count()).select_from(ClientFolder).where(*folders))
        valid_count = func.sum(case((scope.c.status == "validated", 1), else_=0))
        activity = self.db.execute(select(ClientFolder.id, ClientFolder.name, func.count(scope.c.id),
            valid_count).outerjoin(scope, scope.c.client_folder_id == ClientFolder.id).where(*folders)
            .group_by(ClientFolder.id, ClientFolder.name)
            .order_by(func.count(scope.c.id).desc(), ClientFolder.name, ClientFolder.id).limit(10)).all()

        # Approval labels are authoritative; otherwise use the current extracted supplier label.
        supplier_name = func.trim(func.coalesce(InvoiceApproval.supplier,
            InvoiceExtraction.fields["supplier"]["value"].as_string()))
        supplier_scope = select(supplier_name.label("name"), scope.c.client_folder_id.label("client_id"),
            scope.c.status).select_from(scope).outerjoin(InvoiceApproval, current_approval).outerjoin(
            InvoiceExtraction, InvoiceExtraction.invoice_id == scope.c.id).where(
                scope.c.status.in_(["read", "requires_validation", "validated"])).cte("dashboard_suppliers")
        supplier_key = func.lower(supplier_scope.c.name)
        supplier_count = self.db.scalar(select(func.count(func.distinct(supplier_key)))
            .where(supplier_scope.c.name.is_not(None), supplier_scope.c.name != ""))
        suppliers = self.db.execute(select(func.min(supplier_scope.c.name), ClientFolder.id, ClientFolder.name,
            func.count(), func.sum(case((supplier_scope.c.status == "validated", 1), else_=0)))
            .select_from(supplier_scope).join(ClientFolder, ClientFolder.id == supplier_scope.c.client_id)
            .where(supplier_scope.c.name.is_not(None), supplier_scope.c.name != "",
                   ClientFolder.organization_id == organization_id)
            .group_by(supplier_key, ClientFolder.id, ClientFolder.name)
            .order_by(func.count().desc(), func.min(supplier_scope.c.name), ClientFolder.id).limit(10)).all()

        first = max(month_start(since), shift_month(month_start(now), -11)) if since else shift_month(month_start(now), -11)
        bucket = func.date_trunc("month", func.timezone("UTC", scope.c.created_at))
        rows = self.db.execute(select(bucket, func.count(), valid_count).where(scope.c.created_at >= first)
                               .group_by(bucket).order_by(bucket)).all()
        indexed = {stamp.strftime("%Y-%m"): (count, valid) for stamp, count, valid in rows}
        monthly = []
        cursor = first
        while cursor <= now:
            key = cursor.strftime("%Y-%m")
            count, valid = indexed.get(key, (0, 0))
            monthly.append(dict(month=key, invoices=count, validated=valid))
            cursor = shift_month(cursor, 1)
        return DashboardStatistics(period=period, generated_at=now, total_invoices=total,
            status_counts=status_counts, client_count=client_count, supplier_count=supplier_count,
            validated_amounts=totals, invoices_outside_ttc=total - sum(row[2] for row in amounts),
            monthly=monthly,
            client_activity=[dict(id=id_, name=name, invoices=count, validated=valid or 0)
                             for id_, name, count, valid in activity],
            suppliers=[dict(name=name, client_id=id_, client_name=client, invoices=count, validated=valid)
                       for name, id_, client, count, valid in suppliers])
