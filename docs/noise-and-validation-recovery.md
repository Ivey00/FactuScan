# Noisy OCR recovery and visible validation blockers

Two independent problems were reported after the last acceptance test.

## Validation stays disabled after all fields are checked

The screenshot contains an active `duplicate` issue: another invoice in the same
organization has the same supplier and invoice number. All confirmations were
saved, so the disabled save button is expected. Confirmations resolve confidence
warnings; they do not override duplicates, missing values or inconsistent totals.

The review UI now explains availability directly **above** the validation button:
unsaved edits, missing saved confirmations, blocking checks, or ready to validate.
It shows the saved count out of eight. For duplicates, a notice names the blocker
and lists the matching documents with status, deposit date and in-app links that
preserve the active organization. The review is already saved before these links
are displayed, so returning to the original retains its confirmations.

To resolve a duplicate:

1. Compare the linked copies and keep the original.
2. On the spare copy, use **Écarter ce document** and enter a reason. This retains
   the original file and audit history; it is not deletion.
3. Return to the original and click **Relancer les contrôles**. Its saved
   confirmations remain. If no other issue is present, **Valider la facture** is
   enabled and can approve the original.
4. If the files are actually different invoices, correct only an identifier or
   supplier that disagrees with the source document, then confirm and save again.

New read-only endpoint:
`GET /api/v1/invoices/{id}/duplicates?organization_id=UUID&page=1&page_size=10`.
It returns the existing `InvoicePage` contract, enforces membership and invoice
ownership, paginates matching active documents in that organization, excludes
the current invoice and excludes rejected copies. No duplicate check is bypassed
and there is no new automatic rejection/deletion action.

## No text detected in FS-000011-noise.png

The previous page preprocessing applied CLAHE local contrast enhancement to every
image. On the reported synthetic grainy invoice this amplified background noise;
Tesseract `fra --psm 3` returned **zero words**. Running real OCR on the same image
with plain grayscale or light denoising recovered every expected invoice field.

The new OCR preparation preserves the existing contrast pass when its recognition
is strong. If it yields sparse/weak text, recovery measures residual grain on
bright page-background pixels and tries a small median filter without CLAHE for
noisy pages, then unchanged grayscale and Gaussian/Otsu preparation. Selection uses
recognized alphanumeric text and raw Tesseract confidence, without ground truth
or a specific supplier/filename. One complete OCR pass is retained; passes are
not mixed and confidence is not artificially raised.

All passes share the configured page OCR time budget. An optional fallback
timeout retains the completed primary reading, including empty-page results.
The existing token geometry, source metadata, French language, field extraction,
learned confidence cap and amount reconciliation are preserved. This uses the
already installed OpenCV/Pillow/Tesseract libraries, without new dependencies.

The reported image now reads:

| Field | Value |
|---|---|
| Supplier | NACRE SERVICES SARL |
| ICE | 001779962606017 |
| Invoice number | FAC-2026-00011 |
| Date | 2026-01-31 |
| HT | 18804.36 |
| VAT 10% | 473.77 |
| VAT 20% | 2813.34 |
| TTC | 22091.47 |
| Currency | MAD |

The worker stores version `layout-context-v6`, with the existing model-version
suffix when ML is active. Previously saved extractions are not changed until
**Relire le document** is requested. Reprocessing preserves the existing audit
history and does not charge additional upload pages. It replaces current field
values and confirmations only after the existing explicit UI warning.

## Verification and reproduction

Targeted backend tests cover actual reported-image OCR, the noise gate,
coherent bounded fallbacks/timeouts, duplicate listing/tenant isolation/pagination
and successful approval after rejecting the spare copy and rechecking the original.
The complete final backend suite passed **110 tests** (one existing Starlette/httpx
deprecation warning). Frontend lint, TypeScript and production build pass.

The actual OCR replay covers all **75 noisy documents**, plus ten each of clean,
rotated, blurred and low-resolution controls (115 documents). Complete eight-field
extraction on noise improved from **12/75 to 55/75**. Clean and rotation control
totals were unchanged; blurred controls improved from 4/10 to 5/10. The report
also records individually damaged previously correct fields/documents rather than
assuming unchanged aggregate counts prove absence of regressions. The final
115-document replay damaged **zero previously correct fields or complete documents**.
An earlier filter-first trial reached 67/75 complete noisy documents but damaged
three previously correct fields; the final policy preserves strong original
recognition and uses denoising only for weak/empty recovery.

This is a retrospective regression replay including development examples, not a
new untouched benchmark or proof for arbitrary scans. Some difficult noisy images
still require manual correction. The original v4 ML benchmark remains a historical
result. The model was not retrained for this OCR change.

Report: [noise-recovery.json](../datasets/synthetic-v1/reports/noise-recovery.json).
From `factu-scan-saas-backend/`:

```powershell
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m app.ml.evaluate_noise_recovery --workers 4
```

With both application servers and the updated worker running, from the root:

```powershell
node scripts/check-auth-ui.mjs --noise-validation-flow
```

The browser flow uses its own disposable account. It verifies the button is
enabled after eight saved confirmations, blocked with explicit links after a
duplicate appears, and enabled after that copy is set aside and the checks rerun.
It then approves the original and uploads the exact noisy PNG through actual
Celery/ML/OCR, comparing the persisted fields with JSON truth and checking mobile
layout. It cleans only its own account and originals.
The final real browser run passed, including actual approval after resolving a
duplicate and all expected fields from `FS-000011-noise.png` on desktop/mobile.

No database migration, environment changes, model retraining, export redesign or
plan-limit bypass is required. Manual acceptance: resolve your existing duplicate
as described above, then **Relire le document** on the noisy image and compare the
recovered fields with the original before confirmation and validation.
