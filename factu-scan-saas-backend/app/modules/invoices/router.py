from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, File, Form, Query, UploadFile
from fastapi.responses import FileResponse
from starlette.background import BackgroundTask

from app.api.dependencies import CurrentOrganization, CurrentUser, Database
from app.api.integration_access import InvoiceReadAccess, InvoiceUploadAccess
from app.core.config import get_settings
from app.core.errors import DomainError
from app.modules.invoices.schemas import InvoiceDetail, InvoicePage, InvoiceStatus, InvoiceView
from app.modules.invoices.service import InvoiceService
from app.modules.invoices.lifecycle import InvoiceLifecycleService
from app.modules.invoices.schemas import InvoiceUpdateRequest
from app.modules.reviews.schemas import ReasonRequest

router = APIRouter(prefix="/invoices", tags=["Invoices"])


@router.post("", response_model=InvoiceView, status_code=202)
def upload(access: InvoiceUploadAccess, db: Database,
           client_folder_id: Annotated[UUID, Form()], file: Annotated[UploadFile, File()]):
    try:
        data = file.file.read(get_settings().max_upload_mb * 1024 * 1024 + 1)
        return InvoiceService(db).upload(access.organization.id, access.user.id, client_folder_id,
                                        file.filename or "facture", file.content_type, data)
    finally:
        file.file.close()


@router.get("", response_model=InvoicePage)
def list_invoices(access: InvoiceReadAccess, db: Database,
                  client_folder_id: UUID | None = None, status: InvoiceStatus | None = None,
                  search: str = Query(default="", max_length=100),
                  page: int = Query(default=1, ge=1), page_size: int = Query(default=15, ge=1, le=100)):
    return InvoiceService(db).page(access.organization.id, client_folder_id, status, search, page, page_size)


@router.get("/{invoice_id}", response_model=InvoiceDetail)
def detail(invoice_id: UUID, access: InvoiceReadAccess, db: Database):
    return InvoiceService(db).detail(access.organization.id, invoice_id)


@router.patch("/{invoice_id}", response_model=InvoiceDetail)
def update(invoice_id: UUID, data: InvoiceUpdateRequest, organization: CurrentOrganization, user: CurrentUser, db: Database):
    return InvoiceLifecycleService(db).update(organization.id, invoice_id, user.id, data)


@router.delete("/{invoice_id}", status_code=204)
def delete(invoice_id: UUID, data: ReasonRequest, organization: CurrentOrganization, user: CurrentUser, db: Database):
    InvoiceLifecycleService(db).delete(organization.id, invoice_id, user.id, data.revision, data.reason)


@router.get("/{invoice_id}/file")
def original(invoice_id: UUID, access: InvoiceReadAccess, db: Database, download: bool = False):
    service = InvoiceService(db)
    invoice = service.get(access.organization.id, invoice_id)
    path = service.storage.path(invoice.storage_key)
    if not path.is_file():
        raise DomainError(404, "file_missing", "Le document original est indisponible.")
    return FileResponse(path, media_type=invoice.mime_type, filename=invoice.original_filename,
                        content_disposition_type="attachment" if download else "inline",
                        background=BackgroundTask(service.storage.release, path))


@router.get("/{invoice_id}/duplicates", response_model=InvoicePage)
def duplicates(invoice_id: UUID, access: InvoiceReadAccess, db: Database,
               page: int = Query(1, ge=1), page_size: int = Query(10, ge=1, le=100)):
    return InvoiceService(db).duplicates(access.organization.id, invoice_id, page, page_size)


@router.post("/{invoice_id}/retry", response_model=InvoiceDetail)
def retry(invoice_id: UUID, organization: CurrentOrganization, user: CurrentUser, db: Database):
    return InvoiceService(db).retry(organization.id, invoice_id, user.id)


@router.post("/{invoice_id}/reprocess", response_model=InvoiceDetail, status_code=202)
def reprocess(invoice_id: UUID, organization: CurrentOrganization, user: CurrentUser, db: Database):
    return InvoiceService(db).reprocess(organization.id, invoice_id, user.id)
