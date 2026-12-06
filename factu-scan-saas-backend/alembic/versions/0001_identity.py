"""Users, organizations, memberships and revocable browser sessions."""
from alembic import op
import sqlalchemy as sa

revision = "0001_identity"
down_revision = None
branch_labels = None
depends_on = None


def identity_columns():
    return [sa.Column("id", sa.Uuid(), nullable=False),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.PrimaryKeyConstraint("id")]


def upgrade():
    op.create_table("users", *identity_columns(),
                    sa.Column("email", sa.String(254), nullable=False),
                    sa.Column("full_name", sa.String(100), nullable=False),
                    sa.Column("password_hash", sa.String(255), nullable=False),
                    sa.Column("is_active", sa.Boolean(), nullable=False),
                    sa.Column("is_superadmin", sa.Boolean(), nullable=False),
                    sa.UniqueConstraint("email"))
    op.create_table("organizations", *identity_columns(),
                    sa.Column("name", sa.String(150), nullable=False),
                    sa.Column("plan", sa.String(16), nullable=False),
                    sa.Column("owner_id", sa.Uuid(), sa.ForeignKey("users.id"), nullable=False),
                    sa.CheckConstraint("plan IN ('free', 'pro')", name="valid_plan"))
    op.create_index("ix_organizations_owner_id", "organizations", ["owner_id"])
    op.create_table("memberships", *identity_columns(),
                    sa.Column("user_id", sa.Uuid(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
                    sa.Column("organization_id", sa.Uuid(), sa.ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False),
                    sa.Column("role", sa.String(16), nullable=False),
                    sa.UniqueConstraint("user_id", "organization_id"),
                    sa.CheckConstraint("role IN ('owner', 'admin', 'member')", name="valid_role"))
    op.create_index("ix_memberships_user_id", "memberships", ["user_id"])
    op.create_index("ix_memberships_organization_id", "memberships", ["organization_id"])
    op.create_table("auth_sessions", *identity_columns(),
                    sa.Column("user_id", sa.Uuid(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
                    sa.Column("token_hash", sa.String(64), nullable=False),
                    sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
                    sa.UniqueConstraint("token_hash"))
    op.create_index("ix_auth_sessions_user_id", "auth_sessions", ["user_id"])
    op.create_index("ix_auth_sessions_expires_at", "auth_sessions", ["expires_at"])


def downgrade():
    op.drop_table("auth_sessions")
    op.drop_table("memberships")
    op.drop_table("organizations")
    op.drop_table("users")
