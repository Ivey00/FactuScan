# Team roles and email invitations

This checkpoint follows the accepted navigation/invoice lifecycle changes. It
implements the professor's organization roles, invitations by email and Free
one-user limit. API keys, VAT/custom rules and platform administration remain
separate checkpoints.

For Gmail activation, delivery-mode notices and the new received-invitation
notification, see [Gmail setup and troubleshooting](gmail-smtp.md).

## Use the feature locally

The top navbar includes **Équipe**, with **Membres** and **Invitations** tabs.
Members can view the team; owners and administrators can manage permitted roles
and invitations. The same Neumorphic components and breadcrumbs are preserved.

The optional local inbox is already running at **http://localhost:8025**.
It catches development email on SMTP `127.0.0.1:1025`; no forwarding or relay is
configured. Open its received message to get the invitation link. This is a
test mailbox, so no real external email address is needed for local testing.
It is bound to this computer's loopback interface and is not a production inbox.
Its configuration follows the [official Mailpit Docker documentation](https://mailpit.axllent.org/docs/install/docker/).

To start it again from the repository root:

```powershell
docker compose -f factu-scan-saas-backend/compose.mail.yaml up -d
```

This separate Compose project uses the pinned `axllent/mailpit:v1.33.0` image
and does not modify or recreate the existing PostgreSQL/Redis services or volumes.
The existing `.env` files are preserved. Backend defaults use this local inbox;
`.env.example` documents optional `SMTP_HOST`, `SMTP_PORT`, `SMTP_FROM`,
`SMTP_STARTTLS`, `SMTP_USERNAME`, `SMTP_PASSWORD` and `INVITATION_HOURS` settings.
For real delivery, configure an SMTP provider and STARTTLS/credentials. The local
mailbox has no durable volume; it is intended for disposable test messages.

Free remains limited to **one user per organization**. Use your existing Pro
test organization. If necessary, promote only your own development organization
with the existing local helper, from the backend directory:

```powershell
.\.venv\Scripts\python.exe -m scripts.set_plan --email "your-owner-email@example.com" --plan pro
```

Refresh the app afterward. This helper only accepts a loopback PostgreSQL
connection; it exposes no public plan bypass. It now refuses a Free downgrade
while more than one member remains. Pro has no invented numerical seat limit.

## Permissions

| Action | Owner | Administrator | Member |
| --- | --- | --- | --- |
| View members | Yes | Yes | Yes |
| View invitation history | Yes | Yes | No |
| Invite/manage member invitations | Yes, with Pro to send | Yes, with Pro to send | No |
| Invite/manage administrator invitations | Yes, with Pro to send | No | No |
| Change roles to admin/member | Yes | Member role only | No |
| Remove a member | Yes | Yes | No |
| Remove/change an administrator | Yes | No | No |
| Remove/change the owner | No | No | No |
| View own received invitations | Yes | Yes | Yes |

Ownership transfer and self-service team departure are outside this checkpoint.
Removing a membership immediately removes server access to that organization,
while preserving its documents and historical actor references. It does not
delete the user's account, other memberships or other organizations' sessions.
An invited account with no remaining organization sees an explanatory screen and
can sign out. Role and membership checks happen on every backend request; UI
visibility is not the authorization boundary.

## Invitation lifecycle and security

- An owner/admin enters the recipient email and allowed role. Email addresses
  are normalized. Existing members are rejected; revoked/expired invitations,
  or an accepted invitation for a subsequently removed member, can be resent.
- The synchronous SMTP adapter must accept the message before its invitation
  transaction commits. Delivery failures return 503 and roll back new/rotated
  tokens; the UI displays the failure and offers retry through the same action.
  SMTP acceptance confirms handoff to the mail server, not external inbox delivery.
- Tokens use 48 random bytes and SHA-256 hashes in PostgreSQL. Raw tokens are
  absent from API responses, audit details and application persistence. Their
  intended delivery channel is the email message in the recipient's mailbox.
- Default expiry is 72 hours, configurable up to seven days. Resending rotates
  the token and invalidates the old link; repeat sending has a one-minute cooldown.
  Revocation invalidates a pending invitation. Accepted links are single-use.
- Links use `/accept-invite#token=...`; the token fragment is read in the browser,
  then sent in a JSON body. It does not enter page/query-string access logs or
  the usual HTTP Referer. Preview and authentication responses use `no-store`.
- Existing users sign in with the exact invited email, or use their matching
  active session. Wrong-account sessions can be changed on the invitation page.
  New users register directly into the invited organization without creating
  another Free organization. Successful acceptance selects that organization;
  the selection persists through reloads within the browser tab.
- Acceptance locks the organization and invitation, rechecks expiry, token,
  status and Free seat quota, and atomically adds membership plus acceptance.
  Role changes, sending, revoking and joining append team audit events with actor
  and time. Cross-tenant member/invitation IDs return 404.
- Email uses a bounded ten-second SMTP timeout. No automatic background retry,
  transactional mail outbox, delivery/bounce tracking or ownership transfer is
  claimed. If SMTP succeeds but the DB commit fails, a recipient may need a new
  invitation; retry manually. These are explicit delivery limitations.

## Database and API contracts

Migration `72cdc9b74675` adds `invitations` and `organization_team_events`.
It is applied in development, preserving existing tables and data. Invitations
are unique by organization/email and token hash, with constrained role/status,
expiry, sender and acceptance timestamps. Expired state is derived from expiry;
no cleanup timer is needed to invalidate a link.

All paths below are under `/api/v1`. Organization endpoints use their path
organization ID and session membership, rather than a second query ID.

| Method and path | Contract |
| --- | --- |
| `GET /organizations/{id}/members` | `TeamView` with member IDs, users, roles, joined dates and seat limit |
| `PATCH /organizations/{id}/members/{membership_id}` | `{role: admin|member}` → `TeamView` |
| `DELETE /organizations/{id}/members/{membership_id}` | `TeamView` after removal |
| `GET /organizations/{id}/invitations?page=1&page_size=20` | `InvitationPage`, up to 100 per page |
| `POST /organizations/{id}/invitations` | `{email, role}` → `InvitationView`, 201 |
| `POST /organizations/{id}/invitations/{invitation_id}/resend` | Rotated `InvitationView` after SMTP handoff |
| `POST /organizations/{id}/invitations/{invitation_id}/revoke` | Revoked `InvitationView` |
| `POST /invitations/preview` | `{token}` → recipient, organization, role and expiry |
| `POST /invitations/accept` | `{token}`, matching session → updated `AuthView` |
| `POST /invitations/register` | `{token, full_name, password}` → `AuthView`, session cookie, 201 |

Existing authentication, OCR, review and export contracts remain compatible.
`scripts.export_contracts` now generates 37 shared TypeScript types. Backend
code is split across organization team models/repository/service/schemas and
invitation models/repository/service/schemas/router/SMTP transport. Frontend
code separates typed API, hooks, workspace, member actions and acceptance form.

## Verification

Seven focused PostgreSQL API tests passed for Free seats, hashed tokens, expiry,
single use, role restrictions, recipient matching, tenant isolation, removal,
resend cooldown/rotation and SMTP failure rollback. Full regression suite:
**122 passed**, with the existing Starlette/httpx deprecation warning.
Schema comparison found no model/migration differences. Frontend lint,
TypeScript checking and production build passed.

```powershell
# Backend directory
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m alembic check
# Frontend directory
npm.cmd run lint
npx.cmd tsc --noEmit
npm.cmd run build
# Repository root, application servers and local inbox running
node scripts/check-auth-ui.mjs --team-flow
```

The real Edge flow passed with an actual SMTP message received in Mailpit,
opening its fragment link, invited registration, permission enforcement,
owner role change, cancelled/confirmed membership removal, reinvitation,
revocation, single use, existing-account sign-in, switching a wrong-account
session, membership persistence after reload and desktop/mobile layout. Members use compact cards on
phones, with a strict 390px viewport assertion. It creates disposable QA
  accounts and removes only those accounts afterward. Test messages may remain
in the local inbox; they contain no real account credentials.

## Manual acceptance

1. Open Équipe in a Pro test organization. Invite a different test email address.
2. Open http://localhost:8025 and that email. Open its invitation link in a
   private window, create the invited account, and confirm the organization/team.
3. As member, verify that invitation management is unavailable. As owner, change
   the colleague to administrator or back to member; test cancelling/removing them.
4. Send another invitation, revoke it, and verify that its link cannot be used.
   For resend, wait one minute and check that only the latest link works.

Pause here for user acceptance before implementing API keys or VAT/custom rules.
