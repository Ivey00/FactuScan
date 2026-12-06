"""Clean only the uniquely named account created by scripts/check-auth-ui.mjs."""
import re
import sys

from sqlalchemy import delete, select

from app.db.session import SessionFactory
from app.modules.auth.models import AuthSession
from app.modules.organizations.models import Membership, Organization
from app.modules.users.models import User
from app.modules.clients.models import ClientFolder
from app.modules.invoices.models import Invoice
from app.modules.subscriptions.models import UsagePeriod
from app.modules.reviews.models import InvoiceApproval, InvoiceCorrection, ReviewEvent, ReviewState
from app.modules.exports.models import ExportRecord
from app.modules.invitations.models import Invitation
from app.modules.organizations.team_models import TeamEvent
from app.modules.api_keys.models import ApiKey
from app.storage.local import LocalStorage

email = sys.stdin.read().strip()
if not re.fullmatch(r"ui-[0-9a-f-]{36}@example\.com", email):
    raise ValueError("Only a generated browser-check account may be removed")
with SessionFactory.begin() as db:
    user = db.scalar(select(User).where(User.email == email))
    if user:
        organization_ids = select(Organization.id).where(Organization.owner_id == user.id)
        for invoice in db.scalars(select(Invoice).where(Invoice.organization_id.in_(organization_ids))):
            LocalStorage().remove(invoice.storage_key)
        invoice_ids = select(Invoice.id).where(Invoice.organization_id.in_(organization_ids))
        event_ids = select(ReviewEvent.id).where(ReviewEvent.invoice_id.in_(invoice_ids))
        db.execute(delete(InvoiceCorrection).where(InvoiceCorrection.event_id.in_(event_ids)))
        for model in [InvoiceApproval, ReviewEvent, ReviewState]:
            db.execute(delete(model).where(model.invoice_id.in_(invoice_ids)))
        db.execute(delete(ExportRecord).where(ExportRecord.organization_id.in_(organization_ids)))
        db.execute(delete(Invoice).where(Invoice.organization_id.in_(organization_ids)))
        db.execute(delete(ClientFolder).where(ClientFolder.organization_id.in_(organization_ids)))
        db.execute(delete(UsagePeriod).where(UsagePeriod.organization_id.in_(organization_ids)))
        db.execute(delete(AuthSession).where(AuthSession.user_id == user.id))
        db.execute(delete(TeamEvent).where(TeamEvent.organization_id.in_(organization_ids)))
        db.execute(delete(Invitation).where(Invitation.organization_id.in_(organization_ids)))
        db.execute(delete(ApiKey).where(ApiKey.organization_id.in_(organization_ids)))
        # Refuse to remove a generated user still referenced in another tenant.
        if db.scalar(select(TeamEvent.id).where(TeamEvent.actor_id == user.id).limit(1)):
            raise ValueError("Remove the QA organization that references this account first")
        db.execute(delete(Membership).where(Membership.user_id == user.id))
        db.execute(delete(Organization).where(Organization.owner_id == user.id))
        db.delete(user)
