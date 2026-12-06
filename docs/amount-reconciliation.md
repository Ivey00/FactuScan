# Confidence-guided HT, VAT and TTC reconciliation

The reported rotated invoice had HT confidence around 7%, VAT around 51% and TTC
around 64%. The earlier pipeline calculated a missing TTC and flagged inconsistent
totals, but did not replace an implausible weak HT. ML lowered confidence without
reconciling the value. Extraction version `layout-context-v5` adds a separate
review-only reconciliation stage **after ML confidence scoring**.

## Behavior

The rule considers HT, TTC and each already detected VAT group:

- `HT = TTC − sum(VAT amounts)`
- `TTC = HT + sum(VAT amounts)`
- One weak known VAT group: `VAT = TTC − HT − other detected VAT amounts`

Only one amount may be inferred. The target must be missing or below 80%
confidence; each input must be a direct reading at least 50% confident and at
least 15 percentage points above the target. Missing targets are treated as zero
confidence. Contradictory candidate evidence, inferred inputs and human inputs
are excluded. Human corrections are never replaced by this rule. These thresholds
are explicit conservative product choices, not claims of statistical certainty.

If the original amount agrees with the calculation to 0.01, it is kept with its
original source and confidence and receives arithmetic corroboration evidence.
Matching arithmetic does **not** turn a 7% reading into a high-confidence result.

If it disagrees, a supported calculation replaces the weak reading and persists:

- `source="inferred"`, shown as **Calculé · à valider**.
- Confidence `min(55%, minimum input confidence × 0.65)`; inputs at 51% and 64%
  produce a calculated score of 33.15%, rather than an invented high score.
- The original OCR value, score and source, the original evidence, actual formula
  and input values/confidences in `evidence`. The original raw text is retained too.
- A blocking `inferred_value` review issue until the corresponding group is
  confirmed. No automatic validation or export eligibility is granted.

The calculation is visible beside the review field under **Voir le calcul et la
lecture initiale**, as well as in the extraction evidence. Existing response
contracts, original storage, correction history and database schema are preserved.

## Printed VAT rate safeguards

A first replay exposed OCR reading TTC as VAT; subtraction would have overwritten
a correct HT with zero. New replacements must also satisfy the explicitly read
VAT information. For one rate, the proposed HT/VAT/TTC must satisfy that rate to
0.01. No 20% default is assumed. For several rates, only an aggregate feasibility
bound is applied; no individual rate is applied to the entire HT and no missing
per-rate base is invented. Two missing VAT groups cannot be allocated by guessing.
Zero-rate tax amounts must be zero. Positive readings cannot create a negative
base/tax; consistently negative credit notes remain supported.

When no supported replacement exists, readings and blocking validation issues are
kept. The earlier missing-TTC fallback is retained; its existing rate/arithmetic
issues still block approval. All derived values continue to require comparison
with the actual document because the input readings can themselves be wrong.

## Verification

- **103 backend tests passed**, including the reported score pattern, consistent
  weak readings, weak/similar/inferred/ambiguous inputs, missing values, multiple
  rates, credit notes, explicit rate conflicts, TTC mistaken for VAT, mandatory
  inferred-VAT confirmation, post-ML ordering and database persistence.
- Frontend lint, TypeScript and production build pass.
- Frozen OCR/model regression replay across 900 cached documents: **16 wrong or
  missing amounts corrected, zero previously correct values damaged**, with 185
  weak readings corroborated. The prior 135-document test partition had one VAT
  correction and no regression, with 44 corroborated readings.
- This is a **retrospective regression replay**, including development/training
  data and a previously inspected test partition. It is not a fresh held-out
  accuracy claim. Original v4 training/evaluation results remain unchanged.

Reports: [all-document replay](../datasets/synthetic-v1/reports/reconciliation-all.json)
and [prior test-partition replay](../datasets/synthetic-v1/reports/reconciliation-test.json).
The scikit-learn model was not retrained or tuned for this change.

The actual rotated fixture `FS-000002-rotation.png` reproduces the reported pattern:
the weak HT reading `1868.92` (6.53%) becomes inferred `17612.31` (33.07%) from
the directly read TTC/VAT, matching its JSON ground truth. Both readings remain
auditable and the invoice requires validation.

Reproduce from `factu-scan-saas-backend/`:

```powershell
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m app.ml.evaluate_reconciliation --split test
.\.venv\Scripts\python.exe -m app.ml.evaluate_reconciliation --split all
```

With the existing app processes and updated worker running, from the root:

```powershell
node scripts/check-auth-ui.mjs --reconciliation-flow
```

The browser check uses its own disposable account, actual rotated-image upload,
Celery OCR/ML, saved calculated HT/original evidence, required review, page reload
and mobile layout. It cleans only its own test account and originals.

For manual testing, open your existing unvalidated rotated invoice and click
**Relire le document**, accepting the replacement warning. Compare the new HT with
TTC minus VAT, open its calculation evidence, then confirm against the original
before validation. Reprocessing does not charge pages again. All existing invoice
results remain unchanged until reprocessed or newly uploaded.
