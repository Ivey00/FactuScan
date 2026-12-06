"""Invoice workspace deletion and audited metadata changes."""
from alembic import op
import sqlalchemy as sa

revision = "0004_lifecycle"
down_revision = "0003_reviews"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column("invoices", sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True))
    op.add_column("invoices", sa.Column("deleted_by", sa.Uuid(), nullable=True))
    op.create_foreign_key(op.f("fk_invoices_deleted_by_users"), "invoices", "users", ["deleted_by"], ["id"])
    op.create_index(op.f("ix_invoices_deleted_at"), "invoices", ["deleted_at"])
    op.drop_constraint(op.f("ck_invoice_review_events_valid_action"), "invoice_review_events", type_="check")
    op.create_check_constraint(op.f("ck_invoice_review_events_valid_action"), "invoice_review_events",
        "action IN ('correction','confirmation','recheck','validation','reopen','rejection','reprocess','metadata_update','deletion')")


def downgrade():
    # Refuse downgrade with new audit actions, rather than deleting their history.
    op.drop_constraint(op.f("ck_invoice_review_events_valid_action"), "invoice_review_events", type_="check")
    op.create_check_constraint(op.f("ck_invoice_review_events_valid_action"), "invoice_review_events",
        "action IN ('correction','confirmation','recheck','validation','reopen','rejection','reprocess')")
    op.drop_index(op.f("ix_invoices_deleted_at"), table_name="invoices")
    op.drop_constraint(op.f("fk_invoices_deleted_by_users"), "invoices", type_="foreignkey")
    op.drop_column("invoices", "deleted_by")
    op.drop_column("invoices", "deleted_at")
