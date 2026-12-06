from uuid import UUID

from fastapi import APIRouter

from app.api.dependencies import CurrentOrganization, CurrentUser, Database
from app.modules.organizations.team_service import TeamService
from app.modules.organizations.team_schemas import MemberRoleRequest, TeamView
from app.modules.organizations.schemas import OrganizationView
from app.modules.organizations.service import OrganizationService

router = APIRouter(prefix="/organizations", tags=["Organizations"])


@router.get("", response_model=list[OrganizationView])
def list_organizations(user: CurrentUser, db: Database):
    return OrganizationService(db).list_for_user(user.id)


@router.get("/{organization_id}", response_model=OrganizationView)
def get_organization(organization_id: UUID, user: CurrentUser, db: Database):
    return OrganizationService(db).get_for_user(user.id, organization_id)


@router.get("/{organization_id}/members", response_model=TeamView)
def members(organization: CurrentOrganization, db: Database):
    return TeamService(db).view(organization.id, organization.plan)


@router.patch("/{organization_id}/members/{membership_id}", response_model=TeamView)
def change_role(membership_id: UUID, data: MemberRoleRequest, organization: CurrentOrganization, user: CurrentUser, db: Database):
    return TeamService(db).change(organization.id, user.id, membership_id, data.role)


@router.delete("/{organization_id}/members/{membership_id}", response_model=TeamView)
def remove_member(membership_id: UUID, organization: CurrentOrganization, user: CurrentUser, db: Database):
    return TeamService(db).change(organization.id, user.id, membership_id)
