"""Local browser-test fixture for two generated QA accounts. Never sends mail."""
import json
import re
import secrets
import sys
from datetime import timedelta

from sqlalchemy import select
from sqlalchemy.engine import make_url

from app.core.config import get_settings
from app.core.security import hash_token
from app.db.base import utc_now
from app.db.session import SessionFactory
from app.modules.invitations.models import Invitation
from app.modules.organizations.models import Organization
from app.modules.organizations.team_models import TeamEvent
from app.modules.users.models import User


def main():
    request = json.load(sys.stdin)
    owner_email, recipient_email = request["owner"], request["recipient"]
    if owner_email == recipient_email or not all(re.fullmatch(r"ui-[0-9a-f-]{36}@example\.com", value) for value in [owner_email, recipient_email]):
        raise ValueError("Only distinct generated browser-check accounts are allowed")
    if make_url(get_settings().database_url).host not in {"localhost", "127.0.0.1", "::1"}:
        raise ValueError("This fixture requires local PostgreSQL")
    with SessionFactory.begin() as db:
        owner = db.scalar(select(User).where(User.email == owner_email))
        recipient = db.scalar(select(User).where(User.email == recipient_email))
        if not owner or not recipient:
            raise ValueError("Both QA accounts must exist")
        organization = db.scalars(select(Organization).where(Organization.owner_id == owner.id).with_for_update()).one()
        organization.plan = "pro"
        now = utc_now()
        token = secrets.token_urlsafe(48)
        invitation = Invitation(organization_id=organization.id, email=recipient_email, role="member",
            token_hash=hash_token(token), status="pending", expires_at=now + timedelta(hours=1),
            sent_at=now, invited_by=owner.id)
        db.add(invitation)
        db.add(TeamEvent(organization_id=organization.id, actor_id=owner.id, action="qa_fixture_created", details={"recipient": recipient_email}))
        db.flush()
        # Returned only to the guarded QA harness in memory, never persisted/logged.
        print(json.dumps({"invitation_id": str(invitation.id), "organization_id": str(organization.id),
                          "invitation_link": "http://localhost:3000/accept-invite#token=" + token}))


if __name__ == "__main__":
    main()
