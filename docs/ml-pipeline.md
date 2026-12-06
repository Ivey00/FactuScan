# Synthetic dataset and scikit-learn confidence — checkpoint 4

Subsequent refinement: [confidence-guided amount reconciliation](amount-reconciliation.md)
adds a v5 post-ML calculation step for one clearly weaker amount. The v4 measured
benchmark below remains a frozen historical result; the new retrospective replay
is reported separately and the trained model is unchanged.

The review workflow and Excel export were accepted before this checkpoint.
The professor's dataset, degradations, French OCR and scikit-learn requirements
are implemented with actual generated documents, actual OCR and measured results.
Existing environment files, database schema, uploaded originals, API contracts,
client folders and exports are preserved. No tenant invoices are used for training.

## Generated data

`datasets/synthetic-v1/` contains **300 fictitious source invoices** in five original
ReportLab templates: classic, two columns, English, sidebar and minimal. There are
**900 documents**: a digital PDF, a clean raster and one degraded raster per source.
The degraded type cycles through rotation, Gaussian blur, additive noise and low
resolution, giving **75 examples of each degradation** across the whole dataset.
Each document is visibly marked fictitious and has no accounting value.

| Location | Contents |
|---|---|
| `generator.json` | Generator version, count, seed and layout names |
| `manifest.json` | Source ID, layout, split, variant, actual parameters and SHA-256 per document |
| `ground_truth/FS-NNNNNN.json` | All invoice fields, line items, VAT bases/rates/amounts, supplier/customer and dates |
| `documents/` | Generated PDFs and clean/degraded PNGs |
| `observations/` | Cached real extraction, field features/labels, timing and errors per document |
| `collection.json` | OCR version, extraction fingerprint, collection timing/failures |
| `reports/evaluation.json` | Machine-readable measured held-out report |
| `reports/evaluation.md` | Readable field, variant, layout, confidence and review metrics |

Amounts use Decimal and cent rounding; ICE values remain 15-digit strings starting
with zeros. Content includes MAD/EUR/USD, French and English field labels, varied
invoice identifier separators, single/multiple VAT rates and zero VAT. The five
templates vary typography, framing, column order, label placement and totals.
The English template uses English field labels and numeric separators; some item
descriptions remain French. The clean baseline is 1190 × 1684 pixels.

Generation is deterministic on the installed rendering/OCR stack. A repeated
same-config generation reproduces document hashes. Existing unmarked directories
or a different generator seed/count in the same output are rejected; choose a new
output directory for another version. Previously supplied files in
`datasets/generated/` and `datasets/ground_truth/` are untouched.

## Splits and leakage controls

Source invoices, not images, are split by layout:

| Partition | Source invoices | Documents |
|---|---:|---:|
| Training | 210 | 630 |
| Validation/calibration | 45 | 135 |
| Test | 45 | 135 |

Every variant of a source stays in the same partition. All five layouts occur in
every partition. The first 20 pilot invoices are reserved for training, including
the examples inspected during development. Training does not open the test
observation files. The loader rejects source IDs appearing in multiple splits;
evaluation checks test IDs against the trained artifact's training/calibration IDs.
Variants and fields within an invoice are correlated; they are not claimed to be
independent statistical samples.

The evaluated layouts were seen during training. This measures unseen source
invoices from this synthetic generator, not unseen real suppliers/templates.

## Extraction and real observations

Digital PDFs use the existing reliable text-layer path with normalized geometry.
Clean/degraded PNGs use the same Tesseract `fra` and preprocessing as the worker.
No text is substituted from ground truth. The collector records actual predicted
values and compares them with the ground-truth JSON only to form learning labels
and evaluation metrics. A failed OCR task is recorded and fails the run rather
than disappearing from the benchmark.

All **900 documents completed with zero processing failures**, using Tesseract
`5.5.3.20260724`. The observed collection duration was **163.31 seconds** with four
workers on this development machine. Collection limits Tesseract's OpenMP threads
and OpenCV threads to avoid CPU oversubscription. Partial runs can resume from
checksummed observations with matching extraction/feature identities.

A pilot exposed a general extraction defect: PDF glyph spacing can produce
`1,181 .68 USD`. The amount regex now permits whitespace around a decimal
separator, preserving `1181.68` instead of incorrectly falling back to `68.00`.
Regression tests cover French/English separators and this whitespace case.

## Meaningful scikit-learn component

The model estimates whether a **detected field value is correct**, rather than
merely recognizing that a regular expression matched. Its input includes:

- Field/source category and current heuristic confidence.
- Local/global OCR quality and the fraction of weak OCR lines.
- Label context, geometric position, contradictory candidates and damaged labels.
- Value shape, repetition count, ICE format, VAT groups and arithmetic consistency.

Features contain no supplier identity, raw invoice identifier, ground truth, split
name or template name. Training labels come from actual extraction-vs-truth
comparisons. Missing values and inferred/human values are excluded from confidence
training; missing values still count as extraction failures in the report.

The estimator is a `DictVectorizer` plus `HistGradientBoostingClassifier`, followed
by sigmoid calibration on frozen-estimator validation predictions. It uses
scikit-learn **1.9.1**, already installed in the project. Observed sizes:
**4,851 directly extracted training fields**, **1,070 calibration fields** and
**997 directly extracted test fields**. Parameters and seed are in the code and
model metadata. No test labels were used for fitting or parameter selection.

The application uses the conservative policy chosen before test evaluation:

```text
final confidence = min(existing heuristic, learned probability rounded to 4 places)
```

The model can lower confidence and trigger existing review rules. It cannot raise
a heuristic score, alter extracted values, invent VAT/TTC, rewrite human edits,
clear business issues or mark an invoice validated. Inferred TTC remains explicitly
inferred with mandatory review; human corrections remain human. Validation,
confirmation and exports keep their existing behavior.

## Actual held-out results

The [complete report](../datasets/synthetic-v1/reports/evaluation.md) and
[JSON](../datasets/synthetic-v1/reports/evaluation.json) contain the actual values.
There are 135 test documents from 45 held-out source invoices.

| Field | Accuracy, including missing fields |
|---|---:|
| Supplier | 91.11% |
| ICE | 88.89% |
| Invoice number | 88.89% |
| Invoice date | 87.41% |
| HT | 85.93% |
| TTC | 91.85% |
| Currency | 92.59% |
| VAT groups | 85.93% |

All eight field groups were correct on **111/135 documents (82.22%)**. The model
changes confidence only, so these extraction accuracies are shared by the baseline
and model-backed policy. Supplier comparisons ignore case/whitespace; identifiers
remain exact strings, amounts use Decimal equality and VAT comparison matches the
complete rate/amount set. Missing values count as incorrect.

| Confidence scores | Brier ↓ | ECE ↓ | Fields ≥80% | Wrong fields ≥80% |
|---|---:|---:|---:|---:|
| Existing heuristic | 0.03344 | 0.11632 | 865 | 0 |
| Learned probability alone | 0.00573 | 0.00897 | 961 | 1 |
| Deployed conservative cap | 0.02969 | 0.12725 | 865 | 0 |

The learned probability improves these calibration measurements, but using it
alone would accept one wrong field. The deployed cap modestly improves Brier and
**worsens ECE** relative to the heuristic; it must not be described as a fully
calibrated probability. It leaves the automatic anomaly/low-confidence review rate
unchanged at **63.70%** on this test set. No improvement in review volume or
extraction accuracy is claimed for the ML cap. All invoices still need explicit
human confirmation and approval before export, including those labelled `read`.

Every detected test TTC equals ground truth, but 11 were missing. HT has three
wrong detected values and 16 missing values; detected-only aggregate HT MAE is
239.66 native units. The JSON/readable reports also separate numerical errors by
currency; no exchange-rate conversion or cross-currency financial interpretation
is intended. Clean rasters and digital PDFs each achieved 100% all-field accuracy
on these templates. Blur, noise and rotation are harder: all-field accuracy was
27.27%, 16.67% and 45.45% respectively. Low-resolution test variants achieved 100%
at the generated widths; this is not a claim for arbitrary low-quality images.
No independent real-invoice benchmark or statistical confidence interval is claimed.

## Runtime, persistence and fallback

Model files are local under `storage/models/`:

- `field-confidence-v1.joblib`: trained estimator/calibrator bundle.
- `field-confidence-v1.json`: version, features, library version, seed, timestamps,
  source IDs, dataset/extraction hashes and artifact checksum.

Only this trusted local artifact is loaded; invoice uploads are never deserialized
as models. Joblib/pickle artifacts must never come from untrusted sources. The
loader checks feature/library versions and checksum, caches by artifact/metadata
mtime and falls back to the existing heuristic on absent/incompatible/corrupt
artifacts. Inference failure keeps the original fields/scores and logs a warning.
The training command is offline; no public training/model-upload endpoint exists.

The worker stores extraction version
`layout-context-v4+field-confidence-v1` and per-field evidence identifying the
synthetic ML estimate. Without the model it uses `layout-context-v4`. Existing
invoices remain unchanged until an authorized reprocessing/new upload. No schema
migration or frontend API contract change is needed.

Settings are documented in `.env.example`, without changing the working `.env`:

```dotenv
ML_CONFIDENCE_ENABLED=true
# Optional ML_MODEL_PATH; default is ../storage/models/field-confidence-v1.joblib
```

Set `ML_CONFIDENCE_ENABLED=false` and restart the worker to use heuristics alone.
After code changes, restart the worker using the existing documented Windows
Celery command. The development worker was gracefully refreshed and left running.

## Reproduce and verify

From `factu-scan-saas-backend/`, with the existing dependencies and French
Tesseract installed:

```powershell
# Complete default run: generate, real OCR, train/calibrate, held-out evaluation.
.\.venv\Scripts\python.exe -m app.ml.run --workers 4

# Independent stages; collect resumes matching cached observations.
.\.venv\Scripts\python.exe -m app.ml.dataset.generate --count 300 --seed 2026
.\.venv\Scripts\python.exe -m app.ml.collect --workers 4
.\.venv\Scripts\python.exe -m app.ml.train
.\.venv\Scripts\python.exe -m app.ml.evaluate

.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m pip check
```

Every stage accepts `--dataset` (generator: `--output`); training/evaluation accept
`--model`. Use a new directory to change seed/count. The complete runner enforces
at least 300 source invoices. PDF/PNG binaries, observation caches and model binary
are ignored by Git; source code, manifests, JSON ground truth, metadata and measured
reports remain versionable. The existing `.qa/` pilot and browser artifacts are
local only. This experiment does not write tenant data or consume upload quotas.

Observed verification: **87 backend tests passed**, including all prior auth,
tenant, upload, processing, review and Excel tests. Added tests cover deterministic
document hashes, truth arithmetic, all layouts/degradations, split isolation,
pilot reservation, not opening test observations during training, real trained
model serialization/inference, bounded/non-increasing confidence, preserving
values/inferred/human fields, missing/corrupt/nonfinite model fallback, persisted
worker provenance and probability-metric arithmetic. `pip check` passed. One
pre-existing Starlette/httpx deprecation warning remains.

With the existing services/worker running, from the repository root:

```powershell
node scripts/check-auth-ui.mjs --ml-flow
```

This passed an actual browser PDF upload → Celery → trained model → persisted
fields and readable model evidence, plus session persistence, authenticated PDF
preview and 390 px mobile checks. It uses and cleans only its own generated account.
Frontend source did not change in this checkpoint.

## Manual acceptance

1. Open the measured report linked above and inspect the generated documents in
   `datasets/synthetic-v1/documents/`. Each matching JSON lives in
   `datasets/synthetic-v1/ground_truth/` with the same `FS-NNNNNN` source ID.
2. Upload one PDF and a clean or degraded PNG using the existing **Factures** flow.
   Select a few samples; uploading the full offline dataset is unnecessary and
   would correctly consume your plan's upload quota.
3. Compare the extracted fields to that source's JSON. Under **Sources et confiance
   des champs → Éléments détectés**, check the synthetic ML evidence and bounded
   confidence. Difficult scans should still show missing fields/issues for review.
4. Confirm that corrections, validation and Excel export still work. No model result
   should approve an invoice automatically.
5. For an existing unvalidated invoice, **Relire le document** applies the current
   extractor/model after the explicit replacement warning; correction history is
   retained and upload usage is not charged again.

Pause here for user testing. Invitations, API keys, configurable VAT/custom rules,
user/plan administration and application Docker delivery remain later checkpoints.
