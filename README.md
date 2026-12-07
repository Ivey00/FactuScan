# FactuScan

**Live website:** [https://factuscan-free.onrender.com/](https://factuscan-free.onrender.com/)

Multi-tenant invoice processing for accounting firms and SMEs. Existing stack:
Next.js App Router / TypeScript / Tailwind v4 / shadcn Base UI, FastAPI,
PostgreSQL, Redis and Celery. UI copy starts in French.

## Current checkpoint: scoped API keys for integrations

**Équipe → Clés API** now supports scoped creation, a one-time secret, expiry,
usage and revocation. Keys authenticate supported invoice APIs without a browser
session, preserving tenant isolation and plan quotas. See
[contracts, PowerShell examples and acceptance](docs/api-keys.md).

The navbar now includes Équipe: member roles, colleague invitations by email,
resend/revocation and invitation acceptance for existing/new accounts. Free keeps
its one-user limit. The optional local test inbox runs at http://localhost:8025.
See [setup, permissions, contracts and acceptance](docs/team-and-invitations.md).
For real Gmail delivery and invitation notifications, see
[Gmail SMTP setup](docs/gmail-smtp.md). Local Mailpit messages stay on this computer;
real Gmail delivery requires your own app password in the backend environment.

The interface now uses a sticky top navbar, breadcrumbs and Neumorphic tabs
to separate lists, upload, document review and history. Invoice details include
rename/move and confirmed workspace deletion, with retained originals and audit.
See [behavior, API changes and manual acceptance](docs/ui-navigation-and-invoices.md).

Implemented: registration creates a Free organization and owner membership;
login, persistent sessions, logout, membership-scoped organization access,
and responsive Neumorphic authentication pages. Completed slices include client
folders, validated PDF/image uploads, original storage, real Celery/Tesseract
French OCR, extracted fields/confidence, persisted checks, retry recovery,
authenticated document previews and monthly page accounting. The accepted review
checkpoint added the queue, editable fields, per-field confirmation, persistent audit
history, human validation, rejection/reopening and Pro Excel/CSV exports.
Excel (`.xlsx`) is the primary download, with numeric amounts, real dates,
text identifiers that retain leading zeros, and separate Factures/TVA sheets.

The preceding ML checkpoint adds 300 fictitious invoices across five layouts,
900 PDF/clean/degraded documents, source-separated training/calibration/test
partitions and a measured scikit-learn confidence check in the Celery pipeline.
See [methods, real results and manual testing](docs/ml-pipeline.md) and the
[held-out report](datasets/synthetic-v1/reports/evaluation.md).
For the subsequent low-confidence HT/TTC/VAT arithmetic fallback and rotated-image
retest, see [amount reconciliation](docs/amount-reconciliation.md).
For noisy OCR and the duplicate warning that blocks validation after all fields
are confirmed, see [noise and validation recovery](docs/noise-and-validation-recovery.md).

**Configurable VAT/custom rules
and administration remain for later checkpoints.** Dashboard numbers
come from PostgreSQL. We pause after each checkpoint for user testing.

Specifications and architecture: [implementation status](docs/implementation-status.md),
[professor's PDF](docs/Sujet-4-FactuScan.pdf),
[design system](docs/design-system.md), [master specification](docs/FACTUSCAN_AGENT.md).

For client-folder rename/delete, local Pro testing, improved PDF/OCR extraction,
and reprocessing an existing invoice, see [the correction report](docs/extraction-improvements.md).
For repeated supplier names, damaged `Total TT` labels and explicitly marked
HT + TVA calculation when TTC is missing, see [image OCR recovery](docs/image-ocr-recovery.md).
For the review workflow, API contracts, audit schema, export formats and tests,
see [human review and Excel/CSV exports](docs/review-and-export.md).

## Deploy a free Render demo

Use the included [`render.yaml`](render.yaml) and follow the [Render free deployment guide](docs/render-free.md).
This profile combines Next.js, FastAPI and sequential OCR in one free web service,
with originals and jobs stored in PostgreSQL. It requires no paid worker, Redis,
shared disk, or separate storage account. Render's free database expires after
30 days, so this is a demo deployment with a backup plan, not permanent hosting.
The normal local Docker/Celery workflow below remains available.

## Start everything with Docker

The palette button on the login pages and application top bar switches between
light/dark mode and six accent colors. Choices are remembered on this device.
See [appearance preferences](docs/appearance.md).

From the repository root, with Docker Desktop running in Linux container mode:

```powershell
docker compose up -d --build --wait
```

Open **http://localhost:3000/register**. This starts the frontend, FastAPI,
PostgreSQL, Redis, the Celery OCR worker, automatic database migrations and a
local mail inbox. Tesseract with French language data and the synthetic confidence
model are included in the backend image. No host Python, Node.js or Tesseract is
needed. Docker uses separate persistent volumes; register a new Docker account.
Stop old frontend/API servers and the old local Mailpit inbox if their ports are
already occupied.

See [Docker setup, image sharing and verification](docs/docker.md) for backend-only
startup, running from the backend directory, sharing prebuilt images without source,
configuration and persistence. The manual development workflow follows below.

## Start locally on Windows without application containers

Run these commands from the repository root. Preserve your existing `.env` and
`.env.local`; `.env.example` files document supported values for a fresh checkout.
PostgreSQL and Redis Compose remains in its existing backend directory.

```powershell
docker compose -f factu-scan-saas-backend/compose.yaml up -d
cd factu-scan-saas-backend
.\.venv\Scripts\python.exe -m alembic upgrade head
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

In a second terminal, from the repository root:

```powershell
cd factu-scan-saas-frontend
npm.cmd run dev
```

In a third terminal, start the OCR worker (from the repository root):

```powershell
cd factu-scan-saas-backend
.\.venv\Scripts\python.exe -m celery -A app.processing.celery_app:celery_app worker --pool=solo --concurrency=1 --loglevel=INFO
```

The worker also runs the durable job dispatcher; no extra scheduler is required.
Keep the API, frontend, PostgreSQL, Redis and worker running during invoice tests.
French Tesseract (`fra`) must be installed; your existing `TESSERACT_CMD` is reused.

Open **http://localhost:3000/register**. Use `localhost` for both browser and API
URLs; mixing `127.0.0.1` and `localhost` breaks same-site cookie behavior.
Backend API documentation: http://localhost:8000/docs.
Liveness: `/health`; PostgreSQL and migration readiness: `/ready`.

If preparing a new checkout, install the existing dependency files rather than
reinitializing either application:

```powershell
cd factu-scan-saas-backend
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
# Copy .env.example to .env only when .env does not already exist.
```

Run `npm.cmd ci` inside the frontend when dependencies are missing.
The `.cmd` npm entry point works with Windows PowerShell's default script policy.

## Manual acceptance test — checkpoint 1

1. Register with your name, cabinet name, a new e-mail address and a password of
   at least 10 characters. Expect the account page with your real details,
   organization, **Propriétaire** role and **Gratuit** plan.
2. Refresh the page: the session and organization should persist.
3. Log out, then open `/dashboard`: expect redirection to `/login`.
4. Try an incorrect password: expect a readable error. Then log in correctly.
5. Try registering the same e-mail: expect a duplicate-account error.
6. Check empty/invalid fields, show/hide password, keyboard navigation and narrow
   mobile layout. No horizontal scrolling should be required.
7. In an incognito browser, register another organization. Each account should
   see only its own organization. API cross-tenant lookups return 404.

Share approval or adjustments before the next checkpoint is implemented.

## Manual acceptance test — checkpoint 2

1. Log in with your existing account. Open **Dossiers clients** and create your
   first client folder. Only owners/admins can create folders; members can upload.
2. Open **Factures**, select that folder and drop a PDF, PNG, JPEG or TIFF. Limits:
   20 MiB and 20 pages per document. An invalid/protected file must show an error.
3. See **En attente**, then **Lue** or **À valider**. Click the filename to see the
   original alongside the supplier, ICE, invoice number/date, HT, TVA by rate,
   TTC, currency, confidence, detected issues and expandable raw OCR text.
4. Test PDF pagination/zoom, original download and the mobile navigation drawer.
5. Refresh the detail page: original, extraction and checks must persist.
6. Upload a duplicate: expect a duplicate issue. Upload inconsistent totals:
   expect **À valider** and a totals issue. Corrections/export come next.
7. Stop the worker, upload a document, confirm it remains **En attente**, then
   restart the worker: processing should resume without another upload or quota charge.
8. Confirm monthly pages rise once per accepted upload. OCR retries are not
   charged again. Free is 50 pages/month; Pro is 2,000. Failed OCR uploads remain charged.

Generate acceptance samples without replacing any existing samples:

```powershell
cd factu-scan-saas-backend
.\.venv\Scripts\python.exe -m scripts.make_demo_invoices
```

Samples are in `datasets/demo/`: `facture-demo.pdf`, `facture-incoherente.pdf`,
and `facture-scan.png` (the scan duplicates the first PDF). They are fictitious.
This small fixture set is separate from the later academic 300+ invoice generator.

Product decision: Free includes one client folder; Pro allows multiple. Owners
can activate Pro immediately from the plans panel, without payment. See
[plan selection and activation](docs/subscriptions.md). Usage periods use UTC
calendar months and quota reservations are serialized per organization.

## Verification commands

From `factu-scan-saas-backend/`:

```powershell
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m alembic check
.\.venv\Scripts\python.exe -m scripts.export_contracts
```

Tests apply the real Alembic migration to a unique PostgreSQL test schema and
roll back each test. Application data is not truncated. The test schema is
dropped afterwards. The development DB user must be allowed to create schemas.

From `factu-scan-saas-frontend/`:

```powershell
npm.cmd run lint
npx.cmd tsc --noEmit --incremental false
npm.cmd run build
```

The build downloads DM Sans and Plus Jakarta Sans through `next/font/google`;
Google Fonts must be reachable at build time. Browsers use the self-hosted fonts.

With both servers running, from the repository root:

```powershell
node scripts/check-auth-ui.mjs
```

With the worker also running and demo files generated, verify the full new slice:

```powershell
node scripts/check-auth-ui.mjs --invoice-flow
```

To verify only the root redirect and normal/focused/autofilled input contrast
(frontend server only, no test account creation):

```powershell
node scripts/check-auth-ui.mjs --appearance-only
```

This dependency-free check requires Node 24 and Microsoft Edge on Windows
(`EDGE_PATH` can override the executable path). It uses a separate temporary
browser profile, exercises registration → reload → logout → invalid login →
login, checks the 390px mobile layout and surface color, and captures screenshots
under ignored `.qa/`. It removes only its uniquely generated test account.

Checkpoint 1 results on 31 October 2026: **8 PostgreSQL tests passed**; frontend lint,
TypeScript and production build passed; Alembic reported no model/migration
differences; real HTTP health/readiness/docs and all three pages returned 200;
the Edge browser flow and mobile checks passed. The installed Starlette emits a
deprecation warning for its httpx-based TestClient; tests still pass without
changing your pinned dependencies.

Checkpoint 2 verification on 1 November 2026: **22 backend tests passed**, including
real French OCR for PDF and image input; role/tenant checks; quota limits; invalid,
encrypted and oversized files; rollback; bounded retries; stale-worker protection;
and fresh-process worker model registration. `pip check`, frontend lint/typecheck,
build, and Alembic schema comparison passed. The browser upload/Celery/persistence
flow and mobile navigation passed; the PDF renderer is checked for visible page
content rather than just a mounted viewer. No extraction-accuracy benchmark or
calibrated ML confidence is claimed yet.

## Processing and recovery

Upload commits invoice metadata, usage reservation and a durable PostgreSQL job
together after writing the original. Invalid uploads and failed database/file
writes roll back usage. Originals use generated tenant/UUID paths; reads require
membership. Private originals under `storage/uploads/` are ignored by Git.

The worker dispatcher checks pending jobs every 3 seconds, with PostgreSQL
`SKIP LOCKED` allowing multiple dispatchers. Failed broker publication leaves the
job due. Unclaimed messages can be re-published after 60 seconds; worker claims
are idempotent. A 15-minute lease recovers interrupted work. Attempt tokens prevent
an old worker from overwriting a newer attempt. OCR failures retry at most three
times, then show **Échec du traitement** with a manual relaunch button. Relaunch
does not increment usage. Readiness currently checks the database, not worker
availability; the invoice page distinguishes waiting from active processing.

Reliable digital PDF text is now preferred per page with normalized word boxes.
Scanned PDFs and image pages are rasterized and passed to Tesseract `fra`.
OCR tokens and normalized bounding boxes are
stored for future review. Current extraction uses labels/regular expressions;
confidence combines source quality, label proximity, layout, ambiguity and
consistency and is not a calibrated
probability. Missing fields, confidence below 80%, invalid ICE/date, arithmetic
differences over 0.01 and duplicate supplier/number combinations trigger review.
Invoices never become **Validée** automatically. Plausible dates currently mean
2000-01-01 through seven days after today; this is a documented product policy.

PDF rendering uses pinned [pypdfium2](https://pypdfium2.readthedocs.io/en/stable/python_api.html)
with a per-process lock because PDFium is not thread-safe. Browser previews use the
installed React-PDF with a bundled local worker and authenticated requests; TIFF
processing works, with original download offered instead of an inline TIFF preview.

## Session and deployment decisions

The protected dashboard layout/pages explicitly use `instant = false`: their
content waits for a browser-authenticated FastAPI session and is intentionally
absent during prerendering. Public authentication routes keep Next's instant
validation. Cache Components and Partial Prefetching stay enabled globally.

Passwords use Argon2 via pwdlib. Random opaque session tokens live in HttpOnly,
SameSite=Lax cookies; only SHA-256 token hashes are persisted. Sessions expire
after seven days by default; logout revokes the current session server-side.
No authentication tokens are placed in localStorage or frontend environment
variables. Responses containing account data use `Cache-Control: no-store`.

Browser mutations validate Origin and reject cross-site requests. CORS allows
only configured origins with credentials. CLI clients can omit Origin; they
still require authentication for protected endpoints. Frontend and backend must
use the same site. Deployment requires HTTPS, `COOKIE_SECURE=true`, and explicit
`FRONTEND_URL` / `CORS_ORIGINS`. Login throttling, password recovery and e-mail
verification are not implemented in this local development checkpoint.

Application Dockerfiles and the containerized worker are available through the
root Compose setup; see [Docker delivery](docs/docker.md). The earlier backend
Compose files remain available for manual development with existing volumes.
No payment provider or subscription prices have been invented.
