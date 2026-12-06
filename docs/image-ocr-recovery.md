# Image OCR recovery and explicit TTC calculation

Later policy refinement: [amount reconciliation](amount-reconciliation.md) allows
one clearly weaker direct amount to be replaced with an explicitly inferred,
review-only calculation when stronger readings and printed VAT rates support it.
This extends the earlier printed-value/missing-TTC policy described below.

The supplied PixelTech image exposed two independent problems:

* Tesseract merged words from the supplier/customer columns and from payment
  conditions/totals into single lines. A line containing both “Fournisseur” and
  “Client” was correctly distrusted, but this prevented identifying the supplier.
* The printed TTC was read as `Total TT 13 800,00 MA`; the former label pattern
  required `TTC` in full.

The fix separates each OCR line at large horizontal gaps while preserving its
original baseline. Label/value association handles different font heights.
Company repetition in independent areas is supporting evidence, with issuer,
buyer and layout context; the most frequent text is not automatically a supplier.
Wrapped brand names and dotted legal suffixes can corroborate a legal name.

Verified against the actual image with Tesseract `fra`:

| Field | New value | Origin |
|---|---|---|
| Supplier | PIXELTECH SOLUTIONS S.A.R.L. | OCR, supplier block |
| Supplier ICE | 002589741000056 | OCR, supplier column |
| HT | 11500.00 | OCR |
| TVA 20% | 2300.00 | OCR |
| TTC | 13800.00 | OCR, damaged `Total TT` label |

The damaged-label TTC is retained as directly extracted, with confidence capped
at 72% and evidence explaining the incomplete label. It requires human review.
The original printed amount takes precedence over a calculated amount, even if
it disagrees with the arithmetic; disagreement remains a validation issue.

## New fallback policy requested for missing TTC

When no printed TTC can be identified, the extractor can now calculate:

`TTC = detected HT + sum(detected VAT amounts)`

Every operand must have a detected value, confidence of at least 50%, no competing
candidate warning and no inferred source. VAT amounts are used as printed; no
20% rate, missing VAT amount, or taxable base is assumed. Multiple rate groups
are supported by summing their actual amounts.

The result is persisted with `source="inferred"`, confidence capped at 55%, and
the exact arithmetic in `evidence`. The UI shows **Calculé · à vérifier** and a
dedicated `inferred_value` issue always sends the invoice to human review. This
cannot become automatic validation. Missing/unreliable inputs leave TTC missing.
The existing value/confidence/source API structure is unchanged.

This supersedes the v2 “never calculate missing amounts” policy only for TTC.
Extraction version is now `layout-context-v3`. Earlier results are refreshed with
**Relire le document**, without charging additional pages.

## Verification

The new small regression set initially had 4 failures and 5 passes. The full final
backend suite has **58 passing tests**, including actual PixelTech OCR, the
previous digital/scanned PDF cases, no assumed VAT, preservation of conflicting
printed TTC, repeated customer exclusion and persisted review-required inference.
The prior missing-TTC test was intentionally updated for the newly requested
calculation policy. The existing Starlette/httpx deprecation warning remains.

Frontend lint and production build pass. With all application processes running,
the browser image/calculation regression uses a disposable account:

```powershell
node scripts/check-auth-ui.mjs --image-recovery
```

It expects the provided PixelTech PNG and a fictitious `.qa/inferred-ttc.pdf`
containing HT 1000.00 and VAT 200.00, without a TTC line. The latter is a local
test artifact. General backend fixtures do not depend on that artifact.

The live browser checks passed for the actual image (supplier, HT, TTC, persisted
OCR source and mobile image preview) and the missing-TTC sample (calculated label,
1200.00 result and review-required issue). TypeScript also passed. The idle local
worker was refreshed to v3 and remains running with its original configuration.

Remaining limits: low-quality OCR may still damage unrelated fields (the image's
invoice number has a low-confidence missing final digit). Repetition is not proof
of identity, and calculated TTC is not a substitute for checking the source.
