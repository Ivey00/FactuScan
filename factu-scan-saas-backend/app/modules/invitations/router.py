from uuid import UUID

from fastapi import APIRouter, Query, Response

from app.api.dependencies import CurrentOrganization, CurrentUser, Database
from app.modules.auth.router import set_session
from app.modules.auth.schemas import AuthView
from app.modules.invitations.schemas import (InvitationCreate, InvitationPage, InvitationPreview,
                                             InvitationRegister, InvitationToken, InvitationView,
                                             EmailDeliveryView, ReceivedInvitationPage)
from app.modules.invitations.service import InvitationService

router = APIRouter(tags=["Invitations"])


@router.get("/organizations/{organization_id}/invitations/delivery", response_model=EmailDeliveryView)
def delivery(organization: CurrentOrganization, user: CurrentUser, db: Database):
    return InvitationService(db).delivery(organization.id, user.id)


@router.get("/invitations/received", response_model=ReceivedInvitationPage)
def received(user: CurrentUser, db: Database, page: int = Query(1, ge=1), page_size: int = Query(20, ge=1, le=100)):
    return InvitationService(db).received(user, page, page_size)


@router.post("/invitations/received/{invitation_id}/accept", response_model=AuthView)
def accept_received(invitation_id: UUID, data: InvitationToken, user: CurrentUser, db: Database):
    return InvitationService(db).accept_received(invitation_id, data.token, user)


@router.get("/organizations/{organization_id}/invitations", response_model=InvitationPage)
def page(organization: CurrentOrganization, user: CurrentUser, db: Database,
         page: int = Query(1, ge=1), page_size: int = Query(20, ge=1, le=100)):
    return InvitationService(db).page(organization.id, user.id, page, page_size)


@router.post("/organizations/{organization_id}/invitations", response_model=InvitationView, status_code=201)
def send(data: InvitationCreate, organization: CurrentOrganization, user: CurrentUser, db: Database):
    return InvitationService(db).send(organization.id, user.id, data=data)


@router.post("/organizations/{organization_id}/invitations/{invitation_id}/resend", response_model=InvitationView)
def resend(invitation_id: UUID, organization: CurrentOrganization, user: CurrentUser, db: Database):
    return InvitationService(db).send(organization.id, user.id, invitation_id=invitation_id)


@router.post("/organizations/{organization_id}/invitations/{invitation_id}/revoke", response_model=InvitationView)
def revoke(invitation_id: UUID, organization: CurrentOrganization, user: CurrentUser, db: Database):
    return InvitationService(db).revoke(organization.id, user.id, invitation_id)


@router.post("/invitations/preview", response_model=InvitationPreview)
def preview(data: InvitationToken, response: Response, db: Database):
    response.headers["Cache-Control"] = "no-store"
    return InvitationService(db).preview(data.token)


@router.post("/invitations/accept", response_model=AuthView)
def accept(data: InvitationToken, user: CurrentUser, response: Response, db: Database):
    response.headers["Cache-Control"] = "no-store"
    return InvitationService(db).accept(data.token, user)


@router.post("/invitations/register", response_model=AuthView, status_code=201)
def register(data: InvitationRegister, response: Response, db: Database):
    view, token = InvitationService(db).register(data)
    set_session(response, token)
    return view
