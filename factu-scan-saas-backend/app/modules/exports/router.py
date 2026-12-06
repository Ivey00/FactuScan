from datetime import date
from uuid import UUID

from fastapi import APIRouter, Depends, Response

from app.api.dependencies import Database
from app.api.integration_access import ExportReadAccess
from app.modules.exports.schemas import ExportFilters, ExportPreview
from app.modules.exports.service import ExportService
from app.modules.exports.excel_format import MIME_TYPE

router = APIRouter(prefix="/exports", tags=["Invoice exports"])


def filters(client_folder_id: UUID | None = None, uploaded_from: date | None = None, uploaded_to: date | None = None):
    return ExportFilters(client_folder_id=client_folder_id, uploaded_from=uploaded_from, uploaded_to=uploaded_to)


@router.get("/preview", response_model=ExportPreview)
def preview(access: ExportReadAccess, db: Database, selection: ExportFilters = Depends(filters)):
    return ExportService(db).preview(access.organization.id, access.organization.plan, selection)


@router.get("/invoices.csv", response_class=Response, responses={200: {"content": {"text/csv": {"schema": {"type": "string"}}}}})
def export(access: ExportReadAccess, db: Database, selection: ExportFilters = Depends(filters)):
    content = ExportService(db).export(access.organization.id, access.user.id, selection)
    return Response(content, media_type="text/csv; charset=utf-8", headers={
        "Content-Disposition": 'attachment; filename="factuscan-factures-validees.csv"',
        "Cache-Control": "no-store",
    })


@router.get("/invoices.xlsx", response_class=Response, responses={
    200: {"content": {MIME_TYPE: {"schema": {"type": "string", "format": "binary"}}}}
})
def export_excel(access: ExportReadAccess, db: Database, selection: ExportFilters = Depends(filters)):
    content = ExportService(db).export(access.organization.id, access.user.id, selection, file_format="xlsx")
    return Response(content, media_type=MIME_TYPE, headers={
        "Content-Disposition": 'attachment; filename="factuscan-factures-validees.xlsx"',
        "Cache-Control": "no-store",
    })
