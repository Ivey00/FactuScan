from sqlalchemy.orm import Session

from app.core.errors import DomainError
from app.modules.organizations.repository import OrganizationRepository
from app.modules.organizations.team_repository import TeamRepository
from app.modules.organizations.team_schemas import TeamView
from app.modules.api_keys.repository import ApiKeyRepository


class TeamService:
    def __init__(self, db: Session):
        self.db, self.repository = db, TeamRepository(db)

    def authorize(self, organization_id, actor_id, role=None):
        organization = OrganizationRepository(self.db).lock(organization_id)
        actor = self.repository.membership(organization_id, actor_id)
        if actor is None:
            raise DomainError(404, "organization_not_found", "Organisation introuvable.")
        if actor.role not in {"owner", "admin"} or (role == "admin" and actor.role != "owner"):
            raise DomainError(403, "team_role", "Cette action nécessite les droits du propriétaire ou d’un administrateur autorisé.")
        return organization, actor

    def view(self, organization_id, plan):
        return TeamView(members=self.repository.list(organization_id), member_limit=1 if plan == "free" else None)

    def change(self, organization_id, actor_id, membership_id, role=None):
        organization, actor = self.authorize(organization_id, actor_id, role)
        target = self.repository.get(organization_id, membership_id)
        if not target:
            raise DomainError(404, "member_not_found", "Membre introuvable.")
        if target.role == "owner" or (target.role == "admin" and actor.role != "owner"):
            raise DomainError(403, "protected_member", "Seul le propriétaire gère les administrateurs. Le propriétaire ne peut pas être retiré ou modifié.")
        details = {"user_id": str(target.user_id), "before": target.role, "after": role}
        if role is None or role == "member":
            details["revoked_api_keys"] = ApiKeyRepository(self.db).revoke_for_creator(organization_id, target.user_id, actor_id)
        if role is None:
            self.db.delete(target)
        else:
            target.role = role
        self.repository.event(organization_id, actor_id, "member_removed" if role is None else "role_changed", details)
        self.db.commit()
        return self.view(organization_id, organization.plan)

