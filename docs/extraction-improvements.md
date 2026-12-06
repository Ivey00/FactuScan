# Extraction and client-folder corrections

For the subsequent image-specific fixes and the newly requested explicit TTC
calculation policy, see [image OCR recovery](image-ocr-recovery.md). Historical v2
results below describe the earlier “no inferred amounts” behavior.

This change is scoped to the reported extraction failures and client management.
It preserves the existing design, storage, authentication and queue architecture.

## Reproduced causes, before editing

The supplied `datasets/generated/facture-img.pdf` contains one page and 884
characters of usable embedded text. The prior pipeline ignored that text and
always rasterized the PDF. Its OCR word boxes were stored, but extraction received
only strings and average line confidence.

* Supplier: first-header fallback returned `N NOVA STUDIO`, including the separate
  logo initial. It did not correlate the header with the issuer block.
* Invoice number: `FACTURE` and `N° NS-2026-0148` are separate OCR blocks. The
  regular expression required both on a single line. The English `Number`
  variant could also be misread as an identifier (`UMBER`).
* TTC: `TOTAL TTC` and `16 080.00 MAD` are separate, right-aligned blocks. The
  extractor required a label and number on the same line.
* VAT: parentheses in `TVA (20 %)` were unsupported.
* Confidence: candidates were ranked mostly by average OCR confidence; competing
  values, due dates, buyer ICE, label proximity and layout were not considered.
* The existing 22 tests passed because their fixtures did not cover these cases.
  The initial new regression run measured **12 failures and 3 passes**.

## Verified result on the supplied PDF

| Field | Before | After, preferred PDF-text path |
|---|---|---|
| Supplier | N NOVA STUDIO | NOVA STUDIO |
| ICE | 003456789000027 | 003456789000027 |
| Invoice number | missing | NS-2026-0148 |
| Invoice date | 2026-11-01 | 2026-11-01 |
| HT | 13400.00 | 13400.00 |
| TVA | missing | 20%: 2680.00 |
| TTC | missing | 16080.00 |
| Currency | MAD | MAD |

Both the embedded-text and forced French OCR paths pass exact assertions for all
these values. Values remain decimal strings and ISO dates in the API; the UI
continues to format money and dates in French.

## Implementation

* `processing/pdf_text.py`: guarded PDFium character extraction with word boxes;
  rejects sparse/corrupt layers and thin text overlays on large scanned images.
* `processing/layout.py`, `ocr.py`, `documents.py`: normalized line/word geometry,
  spatial neighbors and column-aware context; reliable text pages avoid OCR and
  rendering, while scanned/image pages still use real Tesseract French OCR.
* `processing/supplier.py`: issuer-label and header corroboration, buyer/address
  exclusion, and removal of an isolated logo character only with geometric and
  company-name evidence. A legitimate initial in `A COMPANY` remains intact.
* `processing/field_candidates.py`: contextual invoice IDs with French/English
  labels and exact case/separator preservation; issue-date and issuer-ICE context.
* `processing/amounts.py`, `normalization.py`: split label/value blocks, aliases
  including net à payer / amount due, French and English separators, parenthesized
  explicit VAT rates, and exclusion of table unit prices and neighboring totals.
* `processing/candidates.py`, `extractor.py`, `validation.py`: candidate quality,
  proximity, ambiguity penalties and arithmetic consistency; no amount invention
  or implicit 20% rate. Checks use Decimal with a 0.01 tolerance. A single explicit
  rate can be checked against the whole HT; multiple rates need per-rate bases.
* `processing/pipeline.py`, `repository.py`: per-page PDF-text preference/OCR
  fallback and version `layout-context-v2`.
* `modules/invoices/schemas.py`: existing `value` and `confidence` retained;
  optional `source` and `evidence` metadata added. Old JSON remains readable.
* `features/invoices/components/extraction-fields.tsx` and generated
  `src/types/api.ts`: missing/extracted/source labels, confidence and evidence.
  `inferred` is a reserved explicit source; the current extractor never emits
  inferred amounts. Old records display that their source was not recorded.
* Invoice service/router, feature API/hooks/detail: **Relire le document** queues
  a fresh extraction without charging pages. Pending and validated invoices cannot
  be reprocessed. It replaces machine extraction, not a human validation history.

## Client folders and local Pro testing

Client repository/service/router and feature API/hooks/card/workspace now support
rename (`PATCH /clients/{id}`) and deletion (`DELETE /clients/{id}`). Owners/admins
can manage their own folders. A non-empty folder returns 409, preserving originals,
extraction and financial history. Empty-folder deletion asks for confirmation.
Concurrent upload rechecks the folder after acquiring the organization lock.
CORS now permits authenticated PATCH/DELETE requests.

The Free limit remains enforced. To test several folders, run from the backend:

```powershell
.\.venv\Scripts\python.exe -m scripts.set_plan --email "your-owner-email@example.com" --plan pro
```

Refresh the app afterwards. Use `--plan free` to restore the Free plan. If the
owner has several organizations, specify `--organization-id UUID`. The helper
requires a loopback PostgreSQL connection, selects exactly one owned organization,
and exposes no HTTP endpoint. Existing folders/invoices are never deleted by a
plan change; downgrading only prevents creation beyond the Free limit.

## Verification

From the backend:

```powershell
.\.venv\Scripts\python.exe -m pytest -q --tb=short
.\.venv\Scripts\python.exe -m alembic check
.\.venv\Scripts\python.exe -m scripts.export_contracts
```

Current backend result: **45 passed**, including the supplied PDF in both modes,
scanned PDFs, image input, date/ICE column selection, exact identifier variants,
separators, ambiguity, tax checks, no invented totals, folder CRUD/permissions,
non-empty-folder protection, reprocessing/quota preservation and existing tests.
The installed Starlette/httpx deprecation warning remains. No migration or new
dependency is needed. The optional supplied-PDF regression skips only when that
external fixture is absent in another checkout; synthetic layout tests still run.

Frontend commands: `npm.cmd run lint`, `npx.cmd tsc --noEmit --incremental false`,
`npm.cmd run build`. Browser regression with all three processes running:

```powershell
node scripts/check-auth-ui.mjs --invoice-regressions
```

This uses a disposable account, grants Pro only to that account, exercises the
reported PDF and folder dialogs, then cleans up only its own data.

The live browser regression passed: rename/delete dialogs, unchanged Free limit,
multiple folders after the scoped Pro command, the supplied PDF's exact fields and
source labels, reprocessing without another page charge, non-empty-folder
protection, persisted results and mobile navigation. The idle local worker was
restarted to load the new Python modules; API/frontend configuration was preserved.

## Limits

Confidence remains a conservative heuristic, not a calibrated probability or an
accuracy benchmark. Ambiguous/poor-quality scans may still require human review;
that is preferable to inventing identifiers or amounts. Legal and trading names
can differ, and unusual unlabeled layouts may retain a low-confidence issuer
name. Multiple VAT rates cannot each be applied to the whole HT without taxable
bases. Old stored results stay unchanged until **Relire le document** is used.
Restart the Celery worker after Python source changes; Celery does not hot-reload.
