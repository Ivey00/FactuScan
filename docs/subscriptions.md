# Plans and immediate Pro activation

Users can open **Voir les offres** from the application or reach the same panel
when an action needs Pro: adding a second client folder, inviting colleagues,
exporting Excel/CSV, or uploading after reaching the Free monthly page limit.

The panel compares the existing plans:

| Plan | Pages/month | Client folders | Users | Exports |
| --- | --- | --- | --- | --- |
| Gratuit | 50 | 1 | 1 | Not included |
| Pro | 2,000 | Multiple | Colleague invitations | Excel and CSV of validated invoices |

The organization owner clicks **Choisir Pro**. Activation is immediate and
persistent. No card, payment, subscription price or future charge is configured.
The panel says so explicitly. Admins and members can view the plans and are
directed to the owner for activation.

The form and selected file stay in place when the panel opens. After activation,
the panel closes and the user retries the action. Actions such as uploading files
or sending invitations are never replayed automatically. Monthly usage is retained;
only the available limit increases. Session data, usage, export eligibility and team
limits refresh immediately. Closing the panel leaves the organization unchanged.

## API

`POST /api/v1/subscription/activate-pro?organization_id=UUID` returns the updated
`OrganizationView`. It requires an owner browser session, enforces organization
membership and the existing Origin protections, and rejects API-key authentication.
Activation is idempotent. The selected organization is locked while updating its
plan. There is no downgrade or arbitrary-plan mutation endpoint.

This endpoint currently grants Pro without payment, as intended for this stage.
When payments are introduced, replace immediate activation with a checkout flow
and grant Pro only after verified server-side payment confirmation. Hiding the
button alone would not change the current API behavior.

## Run and verify

For Docker, rebuild from the repository root:

```powershell
docker compose up -d --build --wait
node scripts/check-auth-ui.mjs --plans-flow --docker
```

The browser check creates and removes its own unique test tenant. It verifies all
four plan gates, panel dismissal, a real quota rejection, immediate Pro activation,
preserved client-form input, the unlocked action, quota/export/team updates,
persistence and a mobile-width panel. For manual API/frontend development, omit
`--docker` so test data setup/cleanup uses the local Python environment.

Backend coverage is in `tests/test_subscriptions.py`: owner activation and
idempotency, limits and preserved usage, authentication, role/tenant isolation,
Origin checks and API-key rejection. It uses the existing isolated-schema fixtures.

Verified on 20 November 2026: 16 backend subscription/auth/client tests passed,
frontend TypeScript and lint passed, Linux production images built successfully,
and the Edge plans flow passed all four gates, activation, persistence and mobile
checks. The updated images are running in the existing Docker stack; accounts,
usage and original uploads were retained.
