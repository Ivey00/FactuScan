# FactuScan implementation checkpoints

The professor's `Sujet-4-FactuScan.pdf` governs functionality, `design-system.md`
governs presentation, and `FACTUSCAN_AGENT.md` guides implementation.

## Checkpoint 1: identity and organization isolation

Implemented: registration, login, persistent opaque sessions, session revocation,
current account, membership-scoped organization reads, French authentication UI,
and account overview. Verification results are recorded in the root README.

The initial migration contains `users`, `organizations`, `memberships` and
`auth_sessions`. Registration creates a user, Free organization, owner membership
and session in a single database transaction. The database constrains plan and role
values. Organization queries join the requesting user's membership; unauthorized
and nonexistent organizations return the same 404.

```mermaid
erDiagram
    users ||--o{ memberships : belongs
    organizations ||--o{ memberships : contains
    users ||--o{ organizations : owns
    users ||--o{ auth_sessions : authenticates
```

API prefix: `/api/v1`. Interactive specification: backend `/docs`.

| Method | Path | Request | Response |
|---|---|---|---|
| POST | `/auth/register` | email, password, full_name, organization_name | 201 user + organizations; session cookie |
| POST | `/auth/login` | email, password | 200 user + organizations; session cookie |
| GET | `/auth/me` | session cookie | 200 user + organizations; otherwise 401 |
| POST | `/auth/logout` | optional session cookie | 204; revoke session and clear cookie |
| GET | `/organizations` | session cookie | 200 array of the user's organizations |
| GET | `/organizations/{uuid}` | session cookie | 200 organization + role; otherwise 404 |

Organizations expose `id`, `name`, `plan` (`free`, `pro`), and the current user's
`role` (`owner`, `admin`, `member`). Users expose `id`, `email`, `full_name`.
Errors use `{ "error": { "code": "...", "message": "..." } }`; validation errors
also provide `fields`. Passwords and submitted values are never echoed in errors.
TypeScript contracts are generated from FastAPI's actual OpenAPI schemas.

## Checkpoint 2: client folders, upload, OCR and invoice detail

Implemented and accepted by the user. New tables: `client_folders`, `invoices`,
`invoice_extractions`, `invoice_validation_issues`, `processing_jobs`, `usage_periods`.
Composite folder/organization foreign keys enforce folder ownership in PostgreSQL.
Originals remain in local storage. PostgreSQL is authoritative; Redis transports
Celery tasks. Usage is reserved once at upload, in the invoice/job transaction.
Worker retries and manual relaunches do not reserve pages again.

| Method | Path | Contract |
|---|---|---|
| GET/POST | `/clients?organization_id=UUID` | list folders / create with `{name}` (owner/admin) |
| POST | `/invoices?organization_id=UUID` | multipart `file`, `client_folder_id`; 202 pending invoice |
| GET | `/invoices?organization_id=UUID` | `page`, `page_size`, `search`, `status`, `client_folder_id`; paginated results |
| GET | `/invoices/{id}?organization_id=UUID` | invoice, extraction, issues, attempt count and processing flag |
| GET | `/invoices/{id}/file?organization_id=UUID` | authorized original; `download=true` for attachment |
| POST | `/invoices/{id}/retry?organization_id=UUID` | only failed jobs; reset processing without charging pages |
| GET | `/usage?organization_id=UUID` | UTC month, accepted-upload page count and plan limit |

All endpoints verify current-user membership. Every invoice object lookup is
organization-scoped. Status values: `pending`, `read`, `requires_validation`,
`validated`, `failed`; the worker never emits `validated`. Empty OCR results are
persisted as missing-field review issues, without invented values.

Worker dispatch uses a durable job table, row locks, bounded attempts and claim
tokens. It recovers missed publication and expired leases. Automatic checks are
implemented early to make OCR results reviewable; human correction, validation
and exports are implemented in checkpoint 3 below. Confidence is currently heuristic, with the ML
replacement/evaluation planned for checkpoint 4.

Verification and manual steps are in the root README. Three fictitious acceptance
samples are in `datasets/demo/`. The professor's full dataset requirement remains
pending. Product decisions: Free has one folder; quota month is UTC; plausible
dates are 2000 onward and at most seven days in the future.

## Next checkpoints — await user testing before each

### Checkpoint 2 corrections accepted

Client folders now have role-scoped rename/delete APIs and confirmation dialogs.
Deletion is restricted to empty folders. `scripts.set_plan` enables Pro for one
explicitly selected local owner organization without bypassing Free limits.
Extraction now uses contextual spatial candidates, reliable PDF text with OCR
fallback, exact invoice IDs, supplier/logo discrimination and optional provenance.
`POST /invoices/{id}/reprocess?organization_id=UUID` refreshes unvalidated machine
results without charging pages again. No database migration is needed.
See [root causes, changed files, before/after values and verification](extraction-improvements.md).

### Checkpoint 3: human review and Excel/CSV export — accepted

Implemented: oldest-first review queue, original document beside the editable
form, per-field confirmations, correction history with actor/time/before/after,
rechecks, explicit validation, rejection and reopening with reason. Optimistic
revisions prevent lost updates. A typed immutable application snapshot captures
each approval; only the current validated revision is eligible for Pro exports.
Reopening preserves history and excludes the invoice from subsequent exports.

Migration `0003_reviews` backfills `invoices.revision` and adds review states,
events, corrections, typed approvals and export audit records. Existing invoices,
originals, configuration and page usage remain intact. All organization members
can review and validate; exports additionally require Pro. Owner/admin-only
client-folder operations remain unchanged.

Verified: **74 backend tests passed**, frontend lint/typecheck/production build,
Alembic schema comparison and real Edge review-to-download workflow. See
[contracts, schema, verification and acceptance steps](review-and-export.md).

User-requested refinement: Excel (`.xlsx`) is now the primary download, with French
Factures/TVA worksheets, numeric amounts/dates and text identifiers retaining zeros.
CSV remains available for academic/interchange requirements. Both use the same
eligibility, filters, tenant/Pro controls and hash audit; no new migration is needed.
Six export tests, dependency checks, frontend lint/typecheck/build and actual browser
Excel/CSV downloads passed. The user accepted the Excel format before checkpoint 4.

### Checkpoint 4: dataset and learned confidence — awaiting user testing

Implemented and measured: original ReportLab generator for 300 source invoices,
five templates, JSON truth, clean rasters and rotation/blur/noise/low-resolution
variants (900 documents total). Source-grouped 210/45/45 train/calibration/test
partitions keep all variants together; development pilot sources remain in train.
Real PDF-text/Tesseract observations feed a scikit-learn gradient-boosting field
correctness model and held-out sigmoid calibration. Worker confidence is capped
with the learned estimate; values, inference flags, human review and exports are
preserved. Missing/corrupt models fall back to heuristics.

Verified: 900/900 observations without processing failures, **87 backend tests**,
dependency consistency and actual browser/Celery/model/persistence/mobile flow.
On 135 held-out documents, all-field accuracy is 82.22%; TTC accuracy is 91.85%.
The deployed confidence cap improves Brier slightly but worsens ECE and leaves
review routing unchanged; no real-invoice generalization or review-volume gain
is claimed. Severe blur/noise remain limitations. See [full methods and testing](ml-pipeline.md)
and [measured results](../datasets/synthetic-v1/reports/evaluation.md).

Checkpoint 4 refinement: v5 now reconciles one clearly weaker HT/TTC/VAT amount
after ML scoring using stronger direct operands and explicit VAT-rate checks.
It retains the original reading/evidence and marks replacements inferred with
mandatory review. **103 backend tests passed**; retrospective replay corrected
16 amounts without damaging previously correct values in the cached dataset.
See [rules, limitations and rotated-image retest](amount-reconciliation.md).

### UI refinement: compact navigation and invoice lifecycle — accepted

Sticky top navigation replaces the sidebar, with responsive top menu and
hierarchical breadcrumbs. Neumorphic tabs separate page sections and invoice
review groups, preserving drafts when switching tabs. Invoice metadata can be
renamed/moved with revision checks and audit. Confirmed workspace deletion hides
the invoice from normal access, exports and duplicate matching while retaining
its original, approvals, audit and page accounting. A processing job's lease is
invalidated on deletion. Migration `0004_lifecycle` is applied. **115 backend
tests passed**, frontend lint/typecheck/build passed and the schema matches its
migrations. Real browser layout/lifecycle and review/Excel/CSV/reopen flows passed,
including desktop/mobile and keyboard checks. See
[implementation and acceptance](ui-navigation-and-invoices.md).

### Team and email invitations — accepted

The user accepted the UI checkpoint. This next slice adds a tabbed Équipe page,
role management, member removal and SMTP invitations with resend/revocation.
Tokens are hashed, expiring and single-use; recipient identity and Free's one-user
quota are checked on acceptance. New invited accounts join directly without an
extra organization. An optional isolated local Mailpit inbox is running on
localhost:8025, as requested by the user. Existing environment and DB/Redis
configuration are preserved. Migration `72cdc9b74675` is applied. **122 backend
tests passed**, frontend lint/typecheck/build and the actual browser/SMTP join,
roles and removal flow passed. See [setup and manual acceptance](team-and-invitations.md).

Invitation delivery refinement: the user's report exposed unclear local-inbox
behavior. Delivery-mode notices now distinguish local Mailpit from external SMTP.
Gmail setup is documented with app-password/STARTTLS instructions, implicit TLS
is supported, and a no-send connection/authentication check is available.
Existing accounts have received-invitation notifications and email-link-confirmed
acceptance, preserving the recipient's personal Free organization. See
[configuration and troubleshooting](gmail-smtp.md). Actual Gmail delivery requires
the user's credentials; local connection success is not claimed as Gmail success.
Verification: **129 backend tests passed**, frontend lint/typecheck/build and
desktop/mobile notification plus email-link confirmation browser checks passed.

Latest checkpoint 4 correction: v6 adds noise-aware OCR preparation with bounded
recovery passes. The validation UI now explains its blocking reason and links to
tenant-scoped duplicate matches; resolving a spare copy and rechecking enables
approval while preserving duplicate enforcement and audit history. **110 backend
tests passed**, along with frontend lint/typecheck/build. See
[root causes, checks and manual retest](noise-and-validation-recovery.md).
Actual browser duplicate resolution/approval and noisy OCR passed. The final
retrospective replay improved complete noisy extraction from 12/75 to 55/75,
with no previously correct fields damaged in 115 noise/control documents.

### Scoped API keys — awaiting user testing

Team/invitation and Gmail delivery were accepted by the user. API keys now have
owner/admin management, one-time secrets, hashed storage, independent scopes,
expiry/revocation and authenticated-use metrics. Opt-in integration dependencies
enable invoice reads/upload, folder/usage lookup and exports. Key management and
human validation remain session-only. Creator demotion/removal revokes their keys;
tenant boundaries and Free/Pro quotas remain enforced. Migration `941500d25784`
is applied and matches the model. **137 backend tests passed**, frontend
lint/typecheck/production build and the real desktop/mobile API-key browser flow
passed. See [implementation and acceptance](api-keys.md).

### Remaining checkpoints

5. Configurable VAT/custom rules and super-admin interface.
6. Docker application/worker images, final integration tests and demonstration.

Current invoice data: organizations → client folders → invoices → extraction,
validation issues, review state and append-only application audit records.
Approvals store dates as Date and amounts as Numeric(18,2); extraction JSON keeps
decimal strings with provenance and confidence. Configurable VAT/rules still
require migrations. API keys, invitations and team audit now have their own
tables. ML evaluation exists for the synthetic dataset; platform administration
and remaining delivery/deployment work are pending.
