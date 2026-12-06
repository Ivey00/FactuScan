# Scoped API keys for integrations

The user accepted team invitations and Gmail delivery. This next checkpoint adds
real API-key authentication to the existing invoice APIs, with a Neumorphic
**Équipe → Clés API** interface. Existing navigation and environment files remain
unchanged. API keys are available on Free and Pro: the professor does not specify
a Pro-only key restriction. Existing page quotas and Pro export rules still apply.

## Create and manage a key

Owners and administrators can list, create and revoke their organization's keys.
Members cannot manage keys. Any owner/admin may revoke a key in that organization,
including one created by another manager. These are explicit permission decisions.

1. Open **Équipe → Clés API → Nouvelle clé**.
2. Give the integration a name, select its permissions and validity, then create.
   The default is invoice reading and 90 days; validity is limited to 1–365 days.
3. Copy the secret from the creation dialog. It is masked initially and displayed
   only during creation. Closing/reloading does not reveal it again. If lost,
   revoke it and create another key.
4. **Mes clés** shows name, non-secret prefix, scopes, creator, expiry, status,
   authenticated-request count and last use. Choose **Actualiser les clés** after
   making requests. Revocation requires confirmation; cancellation preserves access.

Secrets are not stored in browser storage or database plaintext. The creation
response and its dialog hold the secret temporarily in memory. The database keeps
only its SHA-256 hash; list/revoke responses and audit details never include it.
Prefixes identify keys without exposing their secret. There is no recovery endpoint.

Keys belong to one organization and to their creator's management access. Demotion
to member or removal from that organization revokes all of that creator's keys
there. Deactivation/missing management membership also prevents authentication.
Already-running requests are not cancelled by revocation.

## Permissions and routes

Send `Authorization: Bearer YOUR_KEY` and the existing `organization_id` query
parameter. The supplied organization must match the key. An Authorization header
takes precedence over a browser cookie: invalid keys never fall back to a session.

| Scope | Enabled routes under `/api/v1` |
| --- | --- |
| `invoices:read` | `GET /invoices`, `GET /invoices/{id}`, `GET /invoices/{id}/file`, `GET /invoices/{id}/duplicates` |
| `invoices:upload` | `POST /invoices`, existing multipart `file` and `client_folder_id` |
| `clients:read` | `GET /clients` |
| `usage:read` | `GET /usage` |
| `exports:read` | `GET /exports/preview`, `GET /exports/invoices.csv`, `GET /exports/invoices.xlsx` |

Permissions are independent. For upload and result polling, enable both invoice
scopes; folder lookup requires `clients:read`. Upload returns 202 and uses the same
storage, PostgreSQL job, Celery OCR and page-accounting pipeline as the browser.
Export requires Pro and eligible human-validated invoices. An empty export is 409.

Team administration, invitation acceptance, API-key management, invoice metadata
edit/delete, retry/reprocessing and human correction/validation remain session-only.
Keys cannot turn themselves into a user login or create more keys. New integration
routes must explicitly opt in with a scoped dependency; they do not inherit access.

Invalid/expired/revoked keys return 401, missing permissions 403, and a mismatched
organization/object 404. Existing error envelopes and invoice response formats are
preserved. API keys appear as Bearer authentication in OpenAPI; a session cookie
is the alternative for these routes. Existing browser CORS origins stay restricted;
Authorization is now an allowed header for those origins. Server-side integrations
without browser Origin headers can use the API directly.

## Windows test without putting a secret in command history

Find your organization ID in the **Utilisation** example. Run in PowerShell:

```powershell
$factuscanSecret = Read-Host "Paste the API key" -AsSecureString
$factuscanHeaders = @{ Authorization = "Bearer " + [System.Net.NetworkCredential]::new('', $factuscanSecret).Password }
Invoke-RestMethod -Uri 'http://localhost:8000/api/v1/invoices?organization_id=YOUR_ORGANIZATION_ID' -Headers $factuscanHeaders
```

Choose `invoices:read` for this example. It returns real tenant data, which can be
an empty list. Revoking the key then repeating the same request must return 401.
Use HTTPS when deployed. No credentials belong in `NEXT_PUBLIC` environment values.

## Persistence and architecture

Migration `941500d25784` adds `api_keys`, with organization/creator/revoker foreign
keys, name, prefix, unique hash, scopes, expiry/revocation timestamps and use metrics.
It is applied in development; `alembic check` found no model/migration differences.
Existing records, database/Redis volumes, SMTP and environment configuration remain
preserved. Creation/revocation append existing organization audit events; role
changes/removal record how many keys they revoked.

Authentication verifies format, hash, creator status/membership, expiry, revocation,
organization and required scope before atomically updating usage. Usage means
**authenticated requests**, including requests that subsequently fail a business
check such as quota or an invalid file. Denied authentication/scope attempts do not
increment the counter. This small metadata transaction occurs before business work;
it does not commit invoice mutations or replace normal quota accounting.

Main backend files: `app/modules/api_keys/{models,schemas,repository,service,router}.py`,
`app/api/integration_access.py`, scoped invoice/client/usage/export routers and team
role-change handling. Frontend files live in `src/features/api-keys/`, separated
into API functions, hooks and focused form/list/secret/panel components. The shared
contract generator now produces 44 types. Scrollable tab lists reveal their active
tab on selection/resize, including the new fourth team tab on phones.

## Verification and acceptance

Eight focused PostgreSQL tests cover hashed persistence, secret exclusion, scope
boundaries, cookie-free reads/uploads, tenant isolation, Free quotas, Pro exports,
expiry, revocation, header precedence, member restrictions, automatic creator-key
revocation and OpenAPI authentication alternatives.

Final verification: **137 backend tests passed**, frontend lint/TypeScript checks
and the production build passed, and the actual desktop/mobile browser flow
passed. The initial sandboxed build could not download the existing Google fonts;
the build succeeded with network access, preserving the font configuration.
The existing Starlette/httpx deprecation warning remains unrelated to this change.

The real browser test creates a disposable QA account, creates a key, verifies
cookie-free Bearer reads and denied scopes from Node, checks real usage, reloads
without exposing the secret, then cancels/confirms revocation and verifies 401.
It checks desktop/mobile tab visibility and masks secrets in screenshots. It sends
no email and preserves the user's Gmail configuration.

```powershell
# Backend directory
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m alembic check
# Frontend directory
npm.cmd run lint
npx.cmd tsc --noEmit
npm.cmd run build
# Repository root, existing app servers running
node scripts/check-auth-ui.mjs --api-keys-flow
```

Manual acceptance: create a read key, save it, make the PowerShell request, refresh
usage, cancel revocation once, then revoke and verify access is rejected. Test the
tabs on mobile. Pause here for user acceptance before VAT/custom rules or admin.
