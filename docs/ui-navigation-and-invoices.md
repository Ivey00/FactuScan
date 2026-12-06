# Compact navigation and invoice management

This checkpoint implements the user's UI adjustments without changing OCR,
accounting checks or the existing deployment configuration.

## Navigation and panels

- The desktop sidebar is replaced by a sticky top navbar. On smaller screens,
  its menu opens from the top; Escape closes it. Organization selection remains
  available for accounts with several memberships.
- Breadcrumbs show Accueil → Factures → Détail de la facture, with links back
  to parent pages. Other main pages show their own parent hierarchy.
- The dashboard separates Synthèse and Derniers dépôts. Invoices separate
  Mes factures, Déposer and Utilisation; client folders separate Mes dossiers
  and Nouveau dossier. `/invoices?tab=upload` opens the upload panel directly.
- An invoice separates Vérification, Document, Champs extraits, Historique
  and Texte OCR. The review form separates Identité, Montants and Validation.
  Field confidence, source/inference details and blocking checks remain available.
- Review and upload panels stay mounted so switching tabs preserves drafts.
  Save corrections before renaming, deleting or reprocessing the invoice.
  This preserves drafts during tab changes; it does not persist unsaved drafts
  across a page reload or navigation to another page.
- Desktop verification retains the document/form split view. Mobile opens
  the original in its own Document tab instead of stacking it above the form.
- Reusable `SoftTabs` wrap installed Base UI primitives with raised containers,
  inset active tabs, keyboard navigation and horizontally scrollable tab lists.
  The surface, typography, color and shadow tokens are preserved.

## Invoice editing and deletion

Open a document in Factures and choose **Modifier** to rename it or move it
to another client folder in the same organization. Choose **Corriger les champs
extraits** to edit the accounting fields in Vérification. A validated invoice
must be reopened before editing; metadata edits also wait for OCR to finish.
File extensions must match the original MIME type. The stored original is
preserved; changing its displayed name does not replace the file.

**Supprimer** asks for a reason and explicit confirmation. It removes the
invoice from normal lists, the review queue, future exports, duplicate matching
and direct document access. It preserves the original, extraction, approval
snapshots and audit events in storage/database. It does not refund consumed
pages. There is no restore or permanent-purge UI in this checkpoint. Client
folders containing retained invoices remain protected against deletion.

All authenticated organization members who can review an invoice can perform
these actions within that organization. Cross-tenant invoice/folder access is
rejected. Requests require the current revision; a concurrent update returns
409 instead of overwriting another user's work. The lifecycle service uses
the existing review/job/organization locking order. Deleting a processing
invoice closes its durable job and clears its lease token, preventing an OCR
worker from publishing results after deletion.

## API and database

Both routes use the existing session cookie and required `organization_id`
query parameter:

| Method and path | Request | Response |
| --- | --- | --- |
| `PATCH /api/v1/invoices/{id}` | `revision`, `original_filename`, `client_folder_id` | Existing `InvoiceDetail` format |
| `DELETE /api/v1/invoices/{id}` | `revision`, `reason` (5–500 characters) | 204 |

Accounting corrections continue to use the existing review API. Existing GET
response structures are unchanged. The shared TypeScript contract generator
includes `InvoiceUpdateRequest`.

Migration `0004_lifecycle` adds nullable `invoices.deleted_at` / `deleted_by`
and extends review actions with `metadata_update` / `deletion`. Metadata
changes record before/after values and readable folder labels. Deletion records
its actor and reason. Existing records remain active with null deletion fields.
Apply migrations normally with `.venv\Scripts\python.exe -m alembic upgrade head`;
never recreate the database or remove its volume. The migration is already
applied in this development environment.

Main implementation files:

- Frontend: `components/layout/{app-shell,navigation,page-breadcrumbs}.tsx`,
  `components/ui/soft/soft-tabs.tsx`, invoice workspace/detail/actions/preview,
  review form/history, dashboard and client workspace components, lifecycle hook
  and typed invoice API functions.
- Backend: `app/modules/invoices/lifecycle.py`, invoice schemas/router/model,
  invoice/review/export/processing repository filters and migration
  `alembic/versions/0004_invoice_lifecycle.py`.
- Checks: `tests/test_invoice_lifecycle.py`,
  `scripts/qa-layout-lifecycle.mjs`, `scripts/qa-tabs.mjs`; existing browser
  helpers now select the relevant tab before interacting with its fields.

## Verification and acceptance

Backend regression suite: **115 passed**. The five lifecycle tests also pass
with additional pending-processing and cross-tenant folder assertions. Coverage
includes revision conflicts, rename/move audit, incompatible names/extensions,
tenant isolation, validated metadata locking, deletion during OCR, hidden deleted
resources, retained originals/approvals/usage, export exclusion and duplicate
matching after deletion. There is one existing Starlette/httpx deprecation warning.

Frontend lint, TypeScript checking and production build pass. `alembic check`
reports no model/migration differences.

Browser check, with both application servers and Celery running:

```powershell
node scripts/check-auth-ui.mjs --layout-flow
node scripts/check-auth-ui.mjs --review-flow
```

The browser layout flow passed, including ArrowRight/Enter navigation and
inspection of desktop/mobile screenshots. The script creates its own isolated QA account, exercises real PostgreSQL,
Celery and OCR, and removes only that account's data afterward. Its layout
checks cover fixed navigation, breadcrumbs, active-tab shadows, keyboard tab
navigation, draft preservation, rename/folder move with history, validation,
cancelled/confirmed deletion, inaccessible deleted detail and 390px layout.
The existing review flow also passed with the new tabs: eight confirmations,
approval, queue removal, actual Excel/CSV downloads with typed Excel values,
persisted approval after reload, reopening and mobile review/export screens.

Manual acceptance:

1. Browse the top navigation and breadcrumbs. Scroll and confirm the navbar
   stays visible. Open and close the top menu on a narrow screen.
2. Open an invoice; change a field, switch tabs and return. Confirm the draft
   remains, then save. Compare Document, fields, history and raw text panels.
3. Rename the document and, if another folder exists, move it. Check history.
   Review Identité and Montants, save all confirmations, then open Validation.
4. On a disposable test invoice, cancel deletion once, then confirm with a
   reason. Confirm it disappears from lists and exports. Used pages stay counted.

Pause here for the user's acceptance before the next functional checkpoint.
