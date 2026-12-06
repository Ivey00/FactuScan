"""Explicit local test helper. No public subscription-bypass endpoint is exposed."""
import argparse
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.engine import make_url

from app.core.config import get_settings
from app.db.session import SessionFactory
from app.modules.organizations.models import Organization
from app.modules.organizations.team_repository import TeamRepository
from app.modules.users.models import User


def main():
    parser = argparse.ArgumentParser(description="Set one owned organization to Free/Pro for local testing.")
    parser.add_argument("--email", required=True, help="Organization owner's e-mail")
    parser.add_argument("--plan", required=True, choices=["free", "pro"])
    parser.add_argument("--organization-id", type=UUID)
    args = parser.parse_args()
    if make_url(get_settings().database_url).host not in {"localhost", "127.0.0.1", "::1"}:
        parser.error("This test helper only operates on a local PostgreSQL connection.")
    with SessionFactory.begin() as db:
        statement = select(Organization).join(User, Organization.owner_id == User.id).where(
            User.email == args.email.strip().lower())
        if args.organization_id:
            statement = statement.where(Organization.id == args.organization_id)
        organizations = db.scalars(statement.with_for_update()).all()
        if len(organizations) != 1:
            parser.error("Specify an existing owner's email and, if needed, --organization-id to select exactly one organization.")
        organization = organizations[0]
        if args.plan == "free" and TeamRepository(db).count(organization.id) > 1:
            parser.error("Free allows one user. Remove extra members before switching this organization to Free.")
        previous = organization.plan
        organization.plan = args.plan
        print(f"{organization.name}: {previous} -> {args.plan}. Refresh the app to load the plan.")


if __name__ == "__main__":
    main()
