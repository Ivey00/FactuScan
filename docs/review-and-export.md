# Human review and Excel/CSV export — checkpoint 3

The extraction and review fixes were accepted; Excel was added at the user's
request as the preferred download. No project directories,
environment files, Compose services or existing originals were replaced. The
next acceptance checkpoint is the complete review-to-export workflow below.

## Responsibilities and schema

Backend `app/modules/reviews/` separates models, schemas, field transformations,
repository, service and router. `app/modules/exports/` separates filters/contracts,
audit model, queries, CSV encoding and HTTP delivery. Frontend
`src/features/reviews/` and `src/features/exports/` each separate API functions,
hooks, components and types. The existing invoice detail hosts the review panel;
the original preview and PDF zoom/page controls remain available.

Migration `0003_reviews` is additive. It backfills the invoice revision with 1,
extends the status constraint with `rejected`, and creates:

| Table | Relationship and data |
|---|---|
| `invoice_review_states` | One per invoice; confirmed field names |
| `invoice_review_events` | Invoice, actor, timestamp, action, revision, reason/details |
| `invoice_corrections` | Event, field, complete old/new values and source/confidence |
| `invoice_approvals` | Invoice/revision unique; actor, supplier, ICE, number, Date, Numeric(18,2) HT/TVA/TTC, currency and VAT groups |
| `export_records` | Organization, actor, timestamp, filters, invoice IDs/count and CSV SHA-256 |

Review/approval audit entries have no edit/delete HTTP API. SQLAlchemy rejects
updates/deletes of review events, corrections and approvals. This is an
application audit trail, not protection against a database administrator using
direct SQL. The disposable browser-account cleanup script uses scoped SQL only
for its own generated `ui-UUID@example.com` account.

The invoice revision increments on writes, including worker transitions.
Review commands require the revision that was read. A stale revision returns
409 `stale_revision`; the UI retains the local draft and offers an explicit reload.
Review, worker completion and reprocessing use a consistent job/organization lock
order. Export holds the organization lock while selecting approval snapshots.

All members of an organization can correct, confirm, validate, reject and reopen
its invoices. All lookups verify membership and invoice ownership. Excel and CSV
require the Pro plan. These are explicit product decisions; Free limits remain
enforced. The local `scripts.set_plan` helper is available for a selected test
organization, as documented in [the extraction report](extraction-improvements.md).

## Review behavior

`read` and `requires_validation` invoices enter the oldest-first review queue.
The form edits supplier, ICE, number, date, HT, TTC, currency and VAT groups.
ICE remains a string. French/English amount separators are accepted and
normalized to decimal strings; VAT rates must be unique and between 0 and 100.
Multiple rates require amounts, not invented per-rate bases.

Changes record old/new metadata and set the changed field's source to `human`.
The UI labels manual corrections rather than displaying their retained initial
OCR confidence as a new reliability estimate. A newly entered VAT amount has no
OCR confidence. Unchanged fields preserve their source, including `inferred`.
Confirmation is recorded separately and does not change the extraction score.

Each of the eight field groups must be confirmed against the original, then saved.
Editing a field unchecks its confirmation. Confirmation resolves only its
low-confidence/inference review requirement. It cannot bypass missing fields,
invalid ICE/date, missing VAT amounts, HT + TVA != TTC, an inconsistent explicitly
stated single VAT rate, or supplier/number duplicates. Decimal tolerance is 0.01.
The existing date policy remains 2000 onward and at most seven days in the future.
No VAT rate or missing amount is invented by the review form.

Validation reruns checks server-side and creates a typed approval snapshot only
when every requirement passes. It returns 409 `validation_blocked` otherwise,
persists the new issues/revision and refreshes the form's controls. Validated
fields are locked but remain readable. The worker never validates automatically.

Documents can be set aside with a reason, preserving originals/history. A
rejected duplicate no longer blocks its original; rerun checks on the original.
Reopening a validated/rejected document requires a reason, clears confirmations
and preserves every previous approval/correction. Old CSV files already downloaded
are not recalled. Reprocessing requires explicit UI confirmation, clears review
confirmations, records the request, and replaces current fields when it completes.
It does not charge pages again.

## API contracts

Prefix `/api/v1`; each endpoint below requires `organization_id=UUID` and the
existing authenticated session cookie. Existing invoice APIs remain compatible;
`revision`, the `rejected` status and `human` source are additive. Generated
TypeScript contracts come from the actual FastAPI OpenAPI schemas.

| Method | Path | Contract |
|---|---|---|
| GET | `/reviews/queue` | Optional `client_folder_id`, `page`, `page_size`; `InvoicePage` |
| GET | `/invoices/{id}/review` | Revision, editable values, confirmations, issues, approval |
| GET | `/invoices/{id}/corrections` | Paginated events with actor/time and field changes |
| POST | `/invoices/{id}/corrections` | `{revision, fields, confirmed_fields}`; updated review |
| POST | `/invoices/{id}/revalidate` | `{revision}`; rerun current checks |
| POST | `/invoices/{id}/validate` | `{revision}`; approved review or 409 |
| POST | `/invoices/{id}/reject` | `{revision, reason}`; 5–500 character reason |
| POST | `/invoices/{id}/reopen` | `{revision, reason}`; clears confirmations |
| GET | `/exports/preview` | Eligible/excluded counts and plan eligibility |
| GET | `/exports/invoices.csv` | Pro-only attachment plus persisted export audit record |
| GET | `/exports/invoices.xlsx` | Pro-only Excel attachment with the same filters and audit |

Preview and both download endpoints support optional `client_folder_id`, `uploaded_from` and
`uploaded_to`. Dates filter **upload dates**, inclusive in UTC. Foreign folders
return 404; reversed date ranges return 422. The download returns 409 for an empty
selection and 413 above 10,000 invoices. Preview is available on Free so the
restriction and real counts are visible.

## Excel format (preferred)

The primary **Télécharger Excel (.xlsx)** button generates a genuine XLSX workbook
using pinned `openpyxl==3.1.5` and `et_xmlfile==2.0.0`. Install the updated backend
requirements in a fresh checkout. No database migration is needed for Excel;
the existing export audit's filter JSON now also records `format` (`xlsx`/`csv`).

- **Factures**: one row per current approved invoice, with French column headings,
  invoice/dossier/supplier/ICE/number, date, HT, VAT summary and total, TTC, currency,
  reviewer and approval date/time in UTC.
- **TVA**: one row per invoice/rate, with invoice UUID/number, numeric percentage,
  numeric VAT amount and currency. Mixed rates are preserved separately.
- Amounts are numeric cells with two-decimal display. Dates are actual spreadsheet
  dates, displayed as `dd/mm/yyyy`; approval times are converted to UTC because
  Excel date cells do not store time zones.
- ICE, invoice numbers and other identifiers are literal text cells, preserving
  their leading zeros without an import configuration step. Text starting with
  `=` stays literal text; no invoice-supplied formula is created. Only controls
  forbidden by XML are removed from exported text.
- Both sheets have frozen headers, filters, readable widths and alternating row
  shading. Worksheet writing streams to temporary XML files to bound memory.

The validated-only selection, tenant/Pro checks, dates/folder filters, empty and
10,000-invoice limits, hash audit and reopen exclusion are shared with CSV.
Excel's ordinary numeric precision is about 15 significant digits; high-precision
accounting interchange can still use the exact decimal strings in CSV.

Excel verification: **6 export tests passed**, covering real workbook content,
numeric/date/text types, leading zeros, multiple VAT rates, negative amounts,
formula-safe text/XML, permissions, tenant isolation, filters, reopening and
content hashing. Frontend lint/typecheck/build and `pip check` passed. The real
Edge workflow downloaded both formats to a fresh directory, opened the XLSX with
`openpyxl` and checked its invoice ID, leading-zero ICE and numeric TTC. Mobile
exports at 390 px passed without horizontal overflow. The earlier full review
suite result below records the checkpoint before this Excel addition.

## CSV format

UTF-8 with BOM, semicolon delimiter, CRLF rows. Exactly one row per currently
validated invoice whose revision matches its approval snapshot. Reopened,
rejected, pending, failed and unvalidated invoices are excluded. The downloaded
selection is recalculated on the server. Numeric amounts use a dot and two
decimals; strings that could execute spreadsheet formulas are prefixed with `'`.
When importing, set ICE and invoice number columns to **text** to preserve zeros.

| Column | Content |
|---|---|
| `invoice_id` | Stable invoice UUID |
| `client` | Client-folder name at export time |
| `supplier` | Approved supplier |
| `ice` | Approved 15-digit string |
| `invoice_number` | Exact approved identifier |
| `invoice_date` | ISO date |
| `amount_ht` | Approved HT |
| `vat_by_rate` | JSON array, e.g. `[{"rate":"20","amount":"200.00"}]` |
| `amount_vat` | Sum of approved VAT amounts |
| `amount_ttc` | Approved TTC |
| `currency` | Approved three-letter code |
| `validated_by` | Reviewer's display name |
| `validated_at` | ISO approval timestamp with timezone |

This is a documented invoice-data CSV. It does not invent ERP account codes,
journal entries, exchange rates or a specific accounting package's import format.

## Verification and manual acceptance

Run from `factu-scan-saas-backend/`:

```powershell
.\.venv\Scripts\python.exe -m alembic upgrade head
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m alembic check
.\.venv\Scripts\python.exe -m scripts.export_contracts
```

From `factu-scan-saas-frontend/`: `npm.cmd run lint`, `npx.cmd tsc --noEmit`,
`npm.cmd run build`. With both servers and the Celery worker running, execute
`node scripts/check-auth-ui.mjs --review-flow` from the root. It creates its own
account, promotes only that account to test Pro, downloads a real CSV, checks
desktop/mobile UI and cleans its own database rows/originals afterward. Screenshots
and test CSV remain in ignored `.qa/`.

Observed on 1 November 2026: the previous **58 tests passed** before new review
tests; the final backend suite has **74 passing tests**. Coverage includes
correction metadata/actor/time, stale revisions, business constraints despite
confirmation, inferred provenance, multiple VAT rates, rejection/reopening,
tenant isolation, immutable approval behavior, CSV filtering/encoding/formula
safety, Free/Pro permissions and export audit hashing. One pre-existing
Starlette/httpx deprecation warning remains. Frontend lint, typecheck, production
build and Alembic comparison pass. Headless Edge exercised correction,
confirmation, validation, session persistence, review queue, Free restriction,
Pro CSV download, reopening and 390 px layouts.

For your acceptance test:

1. Keep API, frontend, PostgreSQL, Redis and the updated worker running. Open
   **À vérifier**, then any extracted invoice. Existing invoices can be reviewed.
2. Compare every field to its original. Edit a value and save; check its before/after
   value and reviewer under **Historique de vérification**. Refresh to check persistence.
3. Try an invalid ICE or inconsistent TTC: saving is allowed for continued review,
   but validation must remain blocked. Restore the correct document values.
4. Check **Vérifié sur l’original** for all eight groups, save, then click
   **Valider la facture**. It should leave the queue and lock the form.
5. On a Pro test organization, open **Exports**, select a dossier/date range
   and click **Télécharger Excel (.xlsx)**. Open it in Excel or LibreOffice and
   check both sheets, sortable columns, numeric totals, dates and leading-zero
   ICE/number values. CSV remains available. Free must
   show its plan restriction.
6. Reopen the invoice with a reason. Confirm its audit history remains, its
   confirmations clear and it disappears from the next export selection.
7. For a duplicate, set aside one copy with a reason and rerun checks on the
   original. Check the mobile layout and PDF/image preview too.

Pause here for user approval. Dataset generation/scikit-learn, team invitations,
API keys, configurable VAT/custom rules, platform administration and application
Docker images remain for the next checkpoints.
