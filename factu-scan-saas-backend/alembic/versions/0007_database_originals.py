"""Optional durable originals for Render's diskless free profile."""
from alembic import op
import sqlalchemy as sa

revision = "0007_database_originals"
down_revision = "941500d25784"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table("stored_originals",
        sa.Column("key", sa.String(255), primary_key=True),
        sa.Column("content", sa.LargeBinary(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False))


def downgrade():
    op.drop_table("stored_originals")
