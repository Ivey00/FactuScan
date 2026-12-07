"""Explicit model registry for migrations; runtime modules import their own models."""
from app.modules.auth.models import AuthSession
from app.modules.organizations.models import Membership, Organization
from app.modules.users.models import User
from app.modules.clients.models import ClientFolder
from app.modules.invoices.models import Invoice, InvoiceExtraction, ValidationIssue
from app.modules.subscriptions.models import UsagePeriod
from app.processing.models import ProcessingJob
from app.modules.reviews.models import ReviewState, ReviewEvent, InvoiceCorrection, InvoiceApproval
from app.modules.exports.models import ExportRecord
from app.modules.invitations.models import Invitation
from app.modules.organizations.team_models import TeamEvent
from app.modules.api_keys.models import ApiKey
from app.storage.models import StoredOriginal

__all__ = ["AuthSession", "Membership", "Organization", "User", "ClientFolder",
           "Invoice", "InvoiceExtraction", "ValidationIssue", "UsagePeriod", "ProcessingJob",
           "ReviewState", "ReviewEvent", "InvoiceCorrection", "InvoiceApproval", "ExportRecord", "Invitation", "TeamEvent", "ApiKey", "StoredOriginal"]
