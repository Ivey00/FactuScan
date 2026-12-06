from uuid import UUID

from fastapi import APIRouter, Query

from app.api.dependencies import CurrentOrganization, CurrentUser, Database
from app.modules.invoices.schemas import InvoicePage
from app.modules.reviews.schemas import CorrectionRequest, ReasonRequest, RevisionRequest, ReviewHistory, ReviewView
from app.modules.reviews.service import ReviewService

router = APIRouter(tags=["Human review"])


@router.get("/reviews/queue", response_model=InvoicePage)
def queue(organization: CurrentOrganization, db: Database, client_folder_id: UUID | None = None,
          page: int = Query(1, ge=1), page_size: int = Query(15, ge=1, le=100)):
    return ReviewService(db).queue(organization.id, client_folder_id, page, page_size)


@router.get("/invoices/{invoice_id}/review", response_model=ReviewView)
def view(invoice_id: UUID, organization: CurrentOrganization, db: Database):
    return ReviewService(db).view(organization.id, invoice_id)


@router.get("/invoices/{invoice_id}/corrections", response_model=ReviewHistory)
def history(invoice_id: UUID, organization: CurrentOrganization, db: Database,
            page: int = Query(1, ge=1), page_size: int = Query(20, ge=1, le=100)):
    return ReviewService(db).history(organization.id, invoice_id, page, page_size)


@router.post("/invoices/{invoice_id}/corrections", response_model=ReviewView)
def save(invoice_id: UUID, data: CorrectionRequest, organization: CurrentOrganization, user: CurrentUser, db: Database):
    return ReviewService(db).save(organization.id, invoice_id, user.id, data)


@router.post("/invoices/{invoice_id}/revalidate", response_model=ReviewView)
def recheck(invoice_id: UUID, data: RevisionRequest, organization: CurrentOrganization, user: CurrentUser, db: Database):
    return ReviewService(db).recheck(organization.id, invoice_id, user.id, data.revision)


@router.post("/invoices/{invoice_id}/validate", response_model=ReviewView)
def approve(invoice_id: UUID, data: RevisionRequest, organization: CurrentOrganization, user: CurrentUser, db: Database):
    return ReviewService(db).approve(organization.id, invoice_id, user.id, data.revision)


@router.post("/invoices/{invoice_id}/reject", response_model=ReviewView)
def reject(invoice_id: UUID, data: ReasonRequest, organization: CurrentOrganization, user: CurrentUser, db: Database):
    return ReviewService(db).reject(organization.id, invoice_id, user.id, data.revision, data.reason)


@router.post("/invoices/{invoice_id}/reopen", response_model=ReviewView)
def reopen(invoice_id: UUID, data: ReasonRequest, organization: CurrentOrganization, user: CurrentUser, db: Database):
    return ReviewService(db).reopen(organization.id, invoice_id, user.id, data.revision, data.reason)
