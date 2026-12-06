from datetime import timedelta
from uuid import UUID

import pytest
from sqlalchemy import func, select

from app.core.errors import DomainError
from app.core.security import hash_password, hash_token
from app.db.base import utc_now
from app.modules.invitations.models import Invitation
from app.modules.organizations.team_models import TeamEvent
from app.modules.organizations.models import Membership, Organization
from app.modules.users.models import User
from tests.test_auth import register


@pytest.fixture
def team(client, db, monkeypatch):
    owner = register(client).json()
    org = owner["organizations"][0]["id"]
    sent = []
    monkeypatch.setattr("app.modules.invitations.service.send_invitation", lambda email, name, role, token: sent.append((email, token)))
    return client, db, org, sent, owner["user"]["id"]


def pro(team):
    team[1].get(Organization, UUID(team[2])).plan = "pro"
    team[1].commit()


def invite(team, email="colleague@example.com", role="member"):
    return team[0].post(f"/api/v1/organizations/{team[2]}/invitations", json={"email": email, "role": role})


def login(client, email="owner@example.com"):
    client.post("/api/v1/auth/logout")
    assert client.post("/api/v1/auth/login", json={"email": email, "password": "My-secret-1234"}).status_code == 200


def add_person(team, email, role):
    _, db, org, _, _ = team
    person = User(email=email, full_name="Collègue Test", password_hash=hash_password("My-secret-1234"))
    db.add(person)
    db.flush()
    membership = Membership(user_id=person.id, organization_id=UUID(org), role=role)
    db.add(membership)
    db.commit()
    return person, membership


def test_free_seat_limit_and_token_storage_preview(team):
    client, db, org, sent, _ = team
    assert invite(team).status_code == 403 and not sent
    pro(team)
    response = invite(team, "COLLEAGUE@example.com")
    assert response.status_code == 201, response.text
    assert response.json()["email"] == "colleague@example.com"
    token = sent[-1][1]
    stored = db.scalar(select(Invitation))
    assert stored.token_hash == hash_token(token) and stored.token_hash != token
    assert "token" not in response.text
    preview = client.post("/api/v1/invitations/preview", json={"token": token})
    assert preview.status_code == 200 and preview.json()["organization_id"] == org
    assert preview.headers["cache-control"] == "no-store"
    assert client.post("/api/v1/invitations/preview", json={"token": "x" * 64}).status_code == 404


def test_invited_registration_joins_without_extra_organization_and_single_use(team):
    client, db, org, sent, _ = team
    pro(team)
    invite(team)
    token = sent[-1][1]
    client.post("/api/v1/auth/logout")
    response = client.post("/api/v1/invitations/register", json={"token": token, "full_name": "Nouveau collègue", "password": "My-secret-1234"})
    assert response.status_code == 201, response.text
    assert response.json()["organizations"][0]["id"] == org
    assert response.json()["organizations"][0]["role"] == "member"
    assert db.scalar(select(func.count()).select_from(Organization)) == 1
    assert db.scalar(select(func.count()).select_from(Membership)) == 2
    assert client.get("/api/v1/auth/me").json()["user"]["email"] == "colleague@example.com"
    assert client.post("/api/v1/invitations/accept", json={"token": token}).status_code == 410
    assert db.scalar(select(TeamEvent).where(TeamEvent.action == "invitation_accepted"))
    assert client.post("/api/v1/clients?organization_id=" + org, json={"name": "Non autorisé"}).status_code == 403


def test_existing_account_exact_recipient_and_membership_removal(team):
    client, db, org, sent, owner_id = team
    pro(team)
    assert invite(team).status_code == 201
    token = sent[-1][1]
    assert client.post("/api/v1/invitations/accept", json={"token": token}).status_code == 403
    client.post("/api/v1/auth/logout")
    registered = register(client, "colleague@example.com").json()
    joined = client.post("/api/v1/invitations/accept", json={"token": token})
    assert joined.status_code == 200 and len(joined.json()["organizations"]) == 2
    person_id = registered["user"]["id"]
    membership = db.scalar(select(Membership).where(Membership.organization_id == UUID(org), Membership.user_id == UUID(person_id)))
    assert client.get(f"/api/v1/organizations/{org}/invitations").status_code == 403
    assert invite(team, "someone@example.com").status_code == 403
    login(client)
    path = f"/api/v1/organizations/{org}/members/{membership.id}"
    assert client.patch(path, json={"role": "admin"}).status_code == 200
    assert db.get(Membership, membership.id).role == "admin"
    assert client.delete(path).status_code == 200
    login(client, "colleague@example.com")
    assert client.get(f"/api/v1/organizations/{org}/members").status_code == 404
    assert len(client.get("/api/v1/auth/me").json()["organizations"]) == 1


def test_admin_cannot_grant_manage_admin_or_owner_but_can_manage_members(team):
    client, db, org, sent, owner_id = team
    pro(team)
    _, admin = add_person(team, "admin@example.com", "admin")
    _, colleague = add_person(team, "member@example.com", "member")
    owner = db.scalar(select(Membership).where(Membership.user_id == UUID(owner_id)))
    login(client, "admin@example.com")
    prefix = f"/api/v1/organizations/{org}"
    assert invite(team, "new-admin@example.com", "admin").status_code == 403
    assert invite(team, "new-member@example.com").status_code == 201
    assert client.patch(prefix + f"/members/{colleague.id}", json={"role": "admin"}).status_code == 403
    assert client.delete(prefix + f"/members/{owner.id}").status_code == 403
    assert client.delete(prefix + f"/members/{admin.id}").status_code == 403
    assert client.delete(prefix + f"/members/{colleague.id}").status_code == 200
    login(client)
    assert client.patch(prefix + f"/members/{owner.id}", json={"role": "member"}).status_code == 403
    assert invite(team, "new-owner@example.com", "owner").status_code == 422


def test_resend_rotation_cooldown_failure_rollback_and_revoke(team, monkeypatch):
    client, db, org, sent, _ = team
    pro(team)
    invitation = invite(team).json()
    first = sent[-1][1]
    path = f"/api/v1/organizations/{org}/invitations/{invitation['id']}"
    assert client.post(path + "/resend").status_code == 429
    stored = db.get(Invitation, UUID(invitation["id"]))
    stored.sent_at -= timedelta(minutes=2)
    db.commit()
    assert client.post(path + "/resend").status_code == 200
    assert client.post("/api/v1/invitations/preview", json={"token": first}).status_code == 404
    second = sent[-1][1]
    stored.sent_at -= timedelta(minutes=2)
    db.commit()
    def fail(*args):
        raise DomainError(503, "email_delivery_failed", "Envoi impossible")
    monkeypatch.setattr("app.modules.invitations.service.send_invitation", fail)
    assert client.post(path + "/resend").status_code == 503
    assert client.post("/api/v1/invitations/preview", json={"token": second}).status_code == 200
    assert invite(team, "failure@example.com").status_code == 503
    assert db.scalar(select(Invitation).where(Invitation.email == "failure@example.com")) is None
    assert client.post(path + "/revoke").json()["status"] == "revoked"
    assert client.post("/api/v1/invitations/preview", json={"token": second}).status_code == 410


def test_expiry_and_acceptance_rechecks_free_plan(team):
    client, db, org, sent, _ = team
    pro(team)
    invite(team)
    token = sent[-1][1]
    stored = db.scalar(select(Invitation))
    stored.expires_at = utc_now() - timedelta(minutes=1)
    db.commit()
    assert client.post("/api/v1/invitations/preview", json={"token": token}).status_code == 410
    assert client.get(f"/api/v1/organizations/{org}/invitations").json()["items"][0]["status"] == "expired"
    stored.expires_at = utc_now() + timedelta(hours=1)
    db.get(Organization, UUID(org)).plan = "free"
    db.commit()
    response = client.post("/api/v1/invitations/register", json={"token": token, "full_name": "Autre collègue", "password": "My-secret-1234"})
    assert response.status_code == 403
    assert db.scalar(select(User).where(User.email == "colleague@example.com")) is None


def test_cross_tenant_members_and_invitations_are_hidden(team):
    client, db, org, sent, _ = team
    pro(team)
    invitation = invite(team).json()
    owner_member = client.get(f"/api/v1/organizations/{org}/members").json()["members"][0]["id"]
    client.post("/api/v1/auth/logout")
    outsider = register(client, "other@example.com").json()["organizations"][0]["id"]
    assert client.get(f"/api/v1/organizations/{org}/members").status_code == 404
    assert client.get(f"/api/v1/organizations/{org}/invitations").status_code == 404
    assert client.post(f"/api/v1/organizations/{outsider}/invitations/{invitation['id']}/revoke").status_code == 404
    assert client.delete(f"/api/v1/organizations/{outsider}/members/{owner_member}").status_code == 404


def test_received_invitations_allow_free_account_to_join_pro_with_email_confirmation(team):
    client, db, org, sent, _ = team
    pro(team)
    invitation = invite(team).json()
    token = sent[-1][1]
    invite(team, "different@example.com")
    delivery = client.get(f"/api/v1/organizations/{org}/invitations/delivery")
    assert delivery.status_code == 200 and "password" not in delivery.text and "username" not in delivery.text
    assert client.get("/api/v1/invitations/received").json()["total"] == 0
    # Guessing an invitation ID never authorizes its sender to accept as recipient.
    assert client.post(f"/api/v1/invitations/received/{invitation['id']}/accept", json={"token": token}).status_code == 404
    client.post("/api/v1/auth/logout")
    personal = register(client, "colleague@example.com").json()["organizations"][0]
    assert personal["plan"] == "free"
    received = client.get("/api/v1/invitations/received?page_size=1").json()
    assert received["total"] == 1 and received["items"][0]["organization_id"] == org
    assert "token" not in str(received)
    assert client.post(f"/api/v1/invitations/received/{invitation['id']}/accept", json={"token": "x" * 64}).status_code == 404
    assert client.post(f"/api/v1/invitations/received/{invitation['id']}/accept").status_code == 422
    accepted = client.post(f"/api/v1/invitations/received/{invitation['id']}/accept", json={"token": token})
    assert accepted.status_code == 200 and len(accepted.json()["organizations"]) == 2
    assert {entry["id"] for entry in accepted.json()["organizations"]} == {personal["id"], org}
    assert db.get(Organization, UUID(personal["id"])).plan == "free"
    assert client.get("/api/v1/invitations/received").json()["total"] == 0
    assert client.post(f"/api/v1/invitations/received/{invitation['id']}/accept", json={"token": token}).status_code == 410
    assert client.get(f"/api/v1/organizations/{org}/invitations/delivery").status_code == 403


def test_received_excludes_revoked_expired_and_enforces_destination_plan(team):
    client, db, org, _, _ = team
    pro(team)
    invitation = invite(team).json()
    stored = db.get(Invitation, UUID(invitation["id"]))
    stored.status = "revoked"
    db.commit()
    client.post("/api/v1/auth/logout")
    register(client, "colleague@example.com")
    path = f"/api/v1/invitations/received/{invitation['id']}/accept"
    assert client.get("/api/v1/invitations/received").json()["total"] == 0
    assert client.post(path, json={"token": "x" * 64}).status_code == 410
    stored.status, stored.expires_at = "pending", utc_now() - timedelta(seconds=1)
    db.commit()
    assert client.get("/api/v1/invitations/received").json()["total"] == 0
    assert client.post(path, json={"token": "x" * 64}).status_code == 410
    stored.expires_at = utc_now() + timedelta(hours=1)
    db.get(Organization, UUID(org)).plan = "free"
    db.commit()
    from app.core.security import hash_token
    stored.token_hash = hash_token("x" * 64)
    db.commit()
    assert client.post(path, json={"token": "x" * 64}).status_code == 403

