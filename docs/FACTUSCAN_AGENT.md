# FactuScan — Master Implementation Prompt (Existing Environment)

You are a senior full-stack engineer, Python engineer, SaaS architect, database engineer, and ML engineer. Build **FactuScan**, an end-to-end modular multi-tenant invoice-processing SaaS, from the professor's `Sujet-4-FactuScan.pdf` and the visual specification `design-system.md`. The team has limited time; implement a working, tested vertical slice early and expand it. Do not replace academic requirements with assumptions.

## 0. Inspect and preserve the existing environment
The user has already installed/configured Windows, VS Code, Python 3.12, Node/npm, Git, Docker, Tesseract (French), PostgreSQL and Redis via Docker Compose, and Next.js with Tailwind v4 and shadcn/ui (Base UI, Nova preset). Do not reinitialize the project or rename folders.

**Actual existing directories:**
- `factu-scan-saas-frontend/` — Next.js App Router, TypeScript, Tailwind CSS, shadcn/ui.
- `factu-scan-saas-backend/` — FastAPI/Python environment.
- `docs/` — source requirements PDF and `design-system.md` (or locate files in repository).
- `datasets/` — synthetic invoices and ground truth.
- `storage/` — local invoice storage.
- `compose.yaml` — PostgreSQL and Redis (inspect existing configuration).

First inspect repository tree, package.json, Python dependencies, environment variable names, Compose services, Git status, and existing code. Reuse working configuration; don't overwrite without need. Do not claim tools/services are running until tested. Never expose or commit secrets.

## 1. Hard architectural rules
- **Modular monolith, not microservices.** Separate frontend and backend into distinct processes and codebases.
- Backend: **router → service → repository → database**. Routers only parse/authenticate requests and call services; services own domain logic; repositories own persistence queries; Pydantic schemas define request/response contracts; models define SQLAlchemy tables.
- Frontend: **route/page → feature components/hooks → typed API client → FastAPI**. No direct SQL, Redis, OCR, or business-rule duplication in Next.js. React components do not contain fetch logic or database logic. Prefer server components where useful and client components for interaction.
- Celery tasks are thin orchestration entry points calling independent document processing services. Redis is a broker/result backend, not the durable source of business truth.
- Avoid giant files. Aim for focused files (typically 50–250 lines); split files when they mix unrelated responsibilities. This is a design guideline, not a reason to split cohesive functions artificially.
- No circular imports, no duplicated domain models, no ad hoc API requests scattered across components, no global mutable tenant state.
- Every backend query and operation involving tenant data must enforce the current organization membership and permissions.
- Code must be runnable and fully implemented: no TODO stubs pretending to work, no mock APIs in completed features, no invented test results.

## 2. Suggested backend structure
```text
factu-scan-saas-backend/
  app/
    main.py
    core/{config.py,security.py,exceptions.py,logging.py}
    db/{base.py,session.py}
    api/{dependencies.py,router.py}
    modules/
      auth/{router.py,schemas.py,service.py}
      users/{models.py,schemas.py,repository.py,service.py,router.py}
      organizations/{models.py,schemas.py,repository.py,service.py,router.py}
      invitations/{models.py,schemas.py,repository.py,service.py,router.py}
      clients/{models.py,schemas.py,repository.py,service.py,router.py}
      invoices/{models.py,schemas.py,repository.py,service.py,router.py}
      reviews/{models.py,schemas.py,repository.py,service.py,router.py}
      vat_rules/{models.py,schemas.py,repository.py,service.py,router.py}
      subscriptions/{models.py,schemas.py,repository.py,service.py,router.py}
      api_keys/{models.py,schemas.py,repository.py,service.py,router.py}
      exports/{schemas.py,service.py,router.py}
    processing/
      celery_app.py
      tasks.py
      pdf_renderer.py
      preprocessing.py
      ocr.py
      candidates.py
      extractor.py
      confidence.py
      validation.py
      pipeline.py
    ml/{features.py,train.py,evaluate.py,model_loader.py}
    storage/{base.py,local.py}
  alembic/versions/
  tests/{unit,integration,api}/
  requirements.txt
  Dockerfile
  .env.example
```
Adjust exact files to avoid unnecessary empty modules; keep boundaries and responsibilities. Centralize DB sessions, current user/org dependencies, transactions, error handling, and settings. Use SQLAlchemy 2.x, Alembic, Pydantic v2, psycopg, pytest. Use Decimal/Numeric for money, UTC timestamps for events, and indexes/uniqueness constraints.

## 3. Suggested frontend structure
```text
factu-scan-saas-frontend/
  src/
    app/
      (auth)/{login,register,accept-invite}/
      (dashboard)/{dashboard,invoices,invoices/[id],review,clients,settings,usage,exports}/
      layout.tsx
      globals.css
    components/
      ui/soft/
      layout/{app-shell,sidebar,topbar,mobile-nav}/
      shared/{page-header,empty-state,loading-state,error-state,confirm-dialog}/
    features/
      auth/{components,hooks,api,types}
      invoices/{components,hooks,api,types}
      review/{components,hooks,api,types}
      clients/{components,hooks,api,types}
      organizations/{components,hooks,api,types}
      subscriptions/{components,hooks,api,types}
      exports/{components,hooks,api,types}
    lib/{api-client.ts,query-client.ts,auth.ts,formatters.ts,errors.ts}
    styles/{tokens.css}
    types/{api.ts}
```
Use actual filesystem-valid Next.js route names and file extensions. Pages should compose feature components, not contain whole application logic. Use TanStack Query for server state, React Hook Form + Zod for forms, Lucide for icons, Sonner for notifications, Motion for restrained animations, react-dropzone for upload, react-pdf for document review. Avoid duplicating server data in unnecessary global state. Configure CORS and API URL consistently. Centralize auth handling and typed request/response contracts; consider generating TS types from FastAPI OpenAPI. No API credentials in NEXT_PUBLIC variables.

## 4. Functional requirements from professor
1. Multi-tenant SaaS: registration/login, organizations, owner/admin/member roles, super-admin, email invitations, API keys, strict data isolation.
2. Client folders: invoices associated with organization-specific client folders.
3. Upload: PDF and images; persistent originals; Celery processing; statuses pending, read, requires validation, validated; expose job/error status without inventing success.
4. Extraction: supplier, ICE, invoice number/date, HT, VAT grouped by rate, TTC, currency, confidence for each field.
5. Checks: abs(HT + VAT - TTC) <= 0.01, ICE exactly 15 digits, plausible date, duplicate supplier+invoice number, low-confidence routing to review.
6. Human validation: view original document and extracted fields, edit fields, persist corrections, re-run checks, mark validated.
7. VAT rates configurable per organization; Pro custom rules.
8. Export validated invoices to CSV; define documented columns; tenant-scoped.
9. Free plan: 50 pages/month and 1 user. Pro plan: 2,000 pages/month, multiple client folders, custom rules, export. Do not invent pricing or payment integration. Unspecified permissions/limits must be explicit product decisions.
10. AI: Tesseract French (`fra`), extraction, confidence; scikit-learn used meaningfully; original generator for >=300 synthetic invoices across >=5 layouts, ground-truth JSON, rotation/blur/noise/low-resolution variants. Evaluate on held-out data and report real metrics.
11. Python/FastAPI, PostgreSQL, Redis, scikit-learn, Docker, GitHub.

## 5. Database design and persistence
Propose ERD and implement normalized models and migrations for at least:
- users (id, email unique, password hash, active, timestamps)
- organizations (id, name, plan, owner, timestamps)
- memberships (user_id, organization_id, role, unique membership)
- invitations (organization_id, email, role, token hash, expiry, acceptance state)
- client_folders (organization_id, name, timestamps)
- invoices (organization_id, client_folder_id, uploaded_by, file path/key, mime, page_count, status, processing error, timestamps)
- invoice_extractions (invoice_id, extracted JSON/fields, per-field confidence, extraction version)
- invoice_validation_issues (invoice_id, rule code, message, severity, resolution)
- invoice_corrections (invoice_id, field, old/new values, actor, timestamp; immutable audit trail)
- vat_rates (organization_id, rate, enabled)
- organization_rules (organization_id, rule configuration)
- api_keys (organization_id, hashed key, scopes, expiry/revocation)
- usage_periods or usage_events (organization_id, month, pages counted, idempotent accounting)
- export_jobs or export_records if needed.

Use foreign keys, sensible unique constraints, indexes, migrations, and tenant-aware queries. Do not store passwords, raw API keys, or invitation tokens in plaintext. File bytes go to file storage; relational metadata goes to PostgreSQL. Never treat Redis as the persistent invoice database. Persist status transitions and failures. Avoid double counting pages on retries. Implement a reliable upload-to-job handoff with transaction-safe design and recovery/retry semantics.

## 6. Redis, Celery, document processing
- Redis is Celery broker and optional result backend; use separate DB numbers or namespacing if helpful.
- Queue task receives invoice ID, not untrusted user-provided file paths; reload tenant-scoped invoice metadata from PostgreSQL.
- Upload service validates MIME/content, size/page limits, tenant/plan quota, saves original safely, records invoice in DB, then schedules processing reliably.
- Worker pipeline: PDF page rendering/image decoding → preprocess → Tesseract `fra` OCR → field candidates → extraction/confidence → business validation → persist results/status.
- Make retry behavior idempotent, bounded, observable. Store meaningful error messages and timestamps; avoid endless retries and duplicate usage accounting.
- Handle scanned PDFs and image PDFs; PDF text-layer extraction may be used as a fallback/optimization without skipping the required OCR demonstration.
- Normalize French number formats, MAD, dates, and ICE as strings (preserve leading zeros).
- Separate confidence from rule validity. Define measurable threshold policy and allow manual review.
- On Windows, if running Celery outside Docker, use `--pool=solo`; Docker Linux worker can use normal worker pool.

## 7. Security and authorization
- Secure password hashing, authenticated sessions or tokens with documented storage/refresh approach, role guards, organization scoping, and safe logout.
- Protect every object lookup from cross-tenant IDOR; do not rely on frontend filters.
- Validate file type, size, and content; safe filenames/storage keys; restrict download to authorized members.
- API keys are hashed, scoped, revocable, shown only once.
- Avoid committing secrets; provide `.env.example`; document CORS, CSRF implications, and rate limits where applicable.
- Test role restrictions, tenant isolation, duplicate handling, and export access.

## 8. REST API contracts
Propose and implement versioned endpoints under `/api/v1` with OpenAPI schemas, e.g.:
- `/auth/register`, `/auth/login`, `/auth/me`, `/auth/logout`
- `/organizations`, `/organizations/{id}/members`, `/organizations/{id}/invitations`
- `/clients`
- `/invoices` (multipart upload, list), `/invoices/{id}` (detail), `/invoices/{id}/file` (authorized original)
- `/reviews/queue`, `/invoices/{id}/corrections`, `/invoices/{id}/validate`
- `/vat-rates`, `/organization-rules`
- `/subscription`, `/usage`
- `/exports/invoices.csv`
- `/api-keys`
- `/admin/...` for super-admin only.

These are suggested routes, not professor-specified names. Define pagination/filtering, consistent error envelopes, HTTP status codes, OpenAPI tags, and examples. Frontend must consume these actual endpoints through one shared client.

## 9. Frontend design and UX
Treat `docs/design-system.md` as the authoritative UI specification. Implement reusable Neumorphism tokens and soft components, not copied shadow strings across pages. Preserve the global cool-grey background, raised/inset physics, typography, restrained violet accent, responsiveness, focus rings, keyboard support, and readable dense financial tables.

Implement real workflows: login/register, organization/client selection, invoice upload with progress, invoice list/status, side-by-side review and correction, VAT settings, subscription usage, team invitations, API keys, CSV export. Show meaningful loading, empty, failure, and success states. Use actual backend data, not placeholder dashboard metrics. If a feature is not yet implemented, label it explicitly instead of presenting fake functionality.

## 10. ML and synthetic dataset
Write a deterministic generator producing >=300 fictitious invoices, >=5 layouts, JSON ground truth and degraded image variants. Use ReportLab/Pillow/OpenCV as appropriate. Keep train/validation/test splits separated by source invoice to prevent leakage from augmented variants. Build a meaningful scikit-learn component (e.g., classification/ranking of field candidates or calibrated confidence); document features, labels, training, persistence, inference, and evaluation. Record actual per-field accuracy, numeric error and confidence/review metrics. No fabricated scores.

## 11. Delivery and verification
Provide:
- Dockerfiles for frontend/backend/worker and updated Compose preserving existing DB/Redis volumes.
- Alembic migrations, database seed/demo script, synthetic dataset generator.
- `.env.example`, README with Windows local commands and Docker commands.
- pytest unit/API/integration tests; frontend lint/typecheck/build and critical UI tests if feasible.
- Health/readiness checks, meaningful logs, and a reproducible demonstration: create account/org → upload sample invoice → worker OCR → review → validate → export CSV.
- Clear implementation status: completed/tested/pending, with exact commands and observed results.

## 12. Execution strategy — very important
First inspect files and report architecture decisions, API contracts, ERD, and implementation order; do not regenerate scaffolding that already works. Then implement **vertical slices** in this order:
1. App startup + DB migrations + auth/organization isolation + frontend login.
2. Upload → persistent invoice → Celery worker → OCR → extracted fields → real invoice detail UI.
3. Validation checks → human review → persistent corrections → CSV export.
4. Dataset generation + scikit-learn training/evaluation + confidence integration.
5. SaaS quotas, invitations, API keys, configurable VAT/custom rules, admin.
6. Design polish, tests, Docker, documentation and demonstration.

After each slice: run tests, inspect errors, verify real persistence, and report changed files. Never create a monolithic file containing an entire layer. If time is short, explicitly identify incomplete requirements rather than silently faking them. Start now with repository inspection and a concise plan, then implement in focused modules.
