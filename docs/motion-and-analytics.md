# FactuScan overview analytics and motion

The overview now contains an organization-scoped analytics section with invoice counts, validated TTC totals and averages by currency, status distribution, monthly activity, client activity, and suppliers associated with client folders. Owners and admins additionally see organization members. The existing purple Bento identity and business workflows remain in place.

## Statistics and accounting rules

`GET /api/v1/dashboard/statistics` is the read-only endpoint approved for this change. It uses the existing session and organization dependencies, accepts `organization_id`, `period=all|30d|90d|365d`, and an optional `client_folder_id`. Existing endpoints and database schemas are unchanged.

- Invoice counts cover the entire filtered organization scope, not a paginated sample. Soft-deleted invoices are excluded.
- Periods use the invoice upload timestamp in UTC. The activity chart shows up to 12 recent calendar months, including zero months.
- TTC totals use only validated invoices with an approval matching the current invoice revision, following the existing export eligibility rule. Reopened, rejected, pending, failed, unvalidated, or stale-approval documents do not contribute money. The UI reports the number of documents outside the TTC totals.
- Currencies are never added together. Each currency has its own exact total, invoice count, and average, rounded to cents with decimal arithmetic. Monetary strings remain exact when formatted in the browser, including values above JavaScript's safe integer range. Financial amounts appear immediately rather than counting through intermediate prices.
- Supplier counts group case-insensitive trimmed labels from current approvals or extracted supplier fields on read/validation-ready/validated documents. They identify labels, not verified legal entities. The supplier table shows the ten most frequent supplier/client associations. Client activity shows the ten most active folders, including empty folders when appropriate.
- Client counts describe folders in the selected organization/client scope; the date filter changes their invoice activity, not their creation date.
- Team information is loaded through the existing member API only when the dashboard user is an owner or admin. It describes the whole organization and is independent of analytics filters. A regular member dashboard does not mount the team component or send its member request. Existing team-route permissions remain unchanged.
- Clicking a status or client opens the existing invoice list with that supported filter. The invoice list does not inherit the dashboard period filter; status links explain this in their title.

Statistics refetch every 30 seconds while foregrounded. Filter changes cancel obsolete requests. Uploads, retries, reprocessing, invoice edits/deletion, reviews, validations, and client mutations invalidate the statistics cache. Organization and logout boundaries retain the existing tenant isolation.

## Motion foundations

Motion for React and Recharts were already installed; no dependencies were added. CSS handles simple interactions and Motion handles shared navigation, page entrance, counters, progress, and folder layouts. Recharts loads only on the dashboard through dynamic imports.

| Token | Duration |
| --- | --- |
| Instant feedback | 100ms |
| Micro-interaction | 180ms |
| Component transition | 260ms |
| Page entrance | 300ms |
| Complex feedback / counter | 480ms |
| Chart entrance/update | 750ms |
| Stagger interval | 55ms |

The shared deceleration curve is `cubic-bezier(0.22, 1, 0.36, 1)`. CSS tokens live in `src/styles/motion.css`; seconds-based JavaScript tokens and reusable variants live in `src/lib/motion.ts`. Durations are expressed in each platform's native units and should be kept in sync.

Reusable exports in `src/components/ui/motion.tsx`:

- `PageTransition`: short fade/translation keyed by pathname. The shell remains mounted, and route/data loading is never postponed for an exit animation.
- `Reveal`: one entrance per mounted card, with shared stagger timing. Ordinary query rerenders do not restart it.
- `AnimatedNumber`: localized integer, decimal, currency or percentage formatting through `Intl.NumberFormat` options. The accessible text always exposes the final value. Animation writes to an `aria-hidden` node rather than triggering React renders on every frame; it stops on cleanup and avoids offscreen animation.
- `AnimatedProgress`: a transform-based fill with the actual reported value and accessible progress semantics.
- `OcrScanner`: a document illustration with a scanning line only when `invoice.status` is pending and `invoice.processing` is true. Queued processing has static feedback. The loop stops on completion/failure/unmount and pauses outside the viewport.

Shared variants include fade/slide entrance and exit, staggered children, and scale entrance/exit. Existing Base UI popup and sheet transitions remain in use.

## Inventory by screen

| Area | Motion and interaction |
| --- | --- |
| Global shell | Page entrance without remounting sidebar/header; moving active navigation background; desktop sidebar collapse/expansion; labeled hidden navigation; mobile drawer; existing popup transitions |
| Overview | Staggered KPI entrance; localized count updates; exact static TTC amounts; animated bar/donut charts with tooltips; foreground refresh and filter loading; animated quota fill |
| Invoice list / review queue | Row hover; status-change feedback; group entrance when the displayed invoice IDs change; table skeletons; existing filters/pagination retained |
| Upload | Drag-state tint/border; file selection/removal entrance/exit; real determinate upload progress or indeterminate progress; error/success feedback |
| Invoice details | Processing-gated scan illustration; document/card and tab entrance; existing readable fields, preview, zoom, validation, retry, and audit workflows preserved |
| Client folders | Entrance and position transitions for creation/removal/filtering; restrained border/shadow feedback on cards containing actions; existing rename/delete dialogs |
| Authentication / exports / team / plans | Shared card, field, button, popup, skeleton, status, and tab feedback; existing Sonner toast entrance/stacking/dismissal behavior retained |

No fake OCR percentages, processing stages, bounding boxes, or simulated progress are displayed. No bulk-selection feature, new supplier-management entity, payment feature, or unsupported page was added. The OCR signature is a state illustration rather than an overlay claiming to locate extracted regions.

## Accessibility

`MotionConfig reducedMotion="user"`, `useReducedMotion`, and CSS media rules honor the system setting. Reduced motion removes decorative loops, translation/press feedback, counters, and chart animation while preserving textual processing/loading information. Counters expose their final value to assistive technology. Financial amounts are exact and static. Charts have textual status counts and an expandable data table for monthly values; their axes start at zero and invoice counts use integer ticks. Base UI retains keyboard/focus management for menus, dialogs and the mobile drawer.

Checks cover form labels, page overflow, Escape dismissal, hidden sidebar labels, regular-member request behavior, contrast across 12 appearance combinations, and reduced-motion OCR behavior. These checks are not a complete screen-reader or WCAG conformance certification.

## Validation

Frontend validation passed `npm.cmd run lint`, `npx.cmd tsc --noEmit`, and `npm.cmd run build`. Both backend and frontend Docker images also built successfully with `docker compose build backend frontend`. The installed Next.js 16.4.3 reports an existing security advisory and interrupted an initial local build after compilation; retry completed successfully. A separate dependency security upgrade is recommended.

PostgreSQL tests ran in disposable backend containers using the project's existing unique-schema / transaction-isolated fixtures:

- Dashboard, authentication and exports: 15 passed in the first run.
- Dashboard, reviews, invoice lifecycle, team invitations and API keys: 38 passed in the regression run.
- Final dashboard suite, including client filtering and member access: 4 passed.

These are overlapping test runs, not 57 unique tests. They cover exact decimal sums, multiple currencies, full-scope counts, period/client filters, current-revision approvals, soft deletion, tenant isolation, session-only access, and the read-only route contract. The only reported warning was the existing Starlette/httpx test-client deprecation. A focused frontend check also verified large decimal currency formatting, small cent amounts, negative amounts, and invalid input.

The Edge suite `scripts/qa-bento-ui.mjs` passed 82 checks with no uncaught browser exceptions, using browser-only API fixtures separate from application code. Its full route matrix covers 11 routes at 320, 390, 768, 1024 and 1440px. Additional checks cover chart totals/filters, sidebar collapse, owner/member visibility, no member fetch for a regular member, real-state OCR start/stop, reduced motion, folder search, popup behavior, and API error recovery. Results and screenshots are in `.qa/bento/results.json` and `.qa/bento/`, including `analytics-1440.png`, `dashboard-390.png`, `analytics-member-390.png`, and `ocr-processing-390.png`.

## Performance comparison

The same headless Edge configuration captured three one-second steady-state animation-frame samples per page after a 600ms settle period. All API responses were isolated fixtures. The before run used the existing Docker frontend on port 3000; the after run used the local production build on port 3001. This tests browser rendering/scripting on this machine, not backend throughput, navigation-load speed, initial bundle cost, or constrained mobile hardware.

| Page | Frames/s before → after | Browser task time per sample before → after | Heap before → after |
| --- | --- | --- | --- |
| Invoices | 61.0 → 60.3 | 33.8ms → 34.2ms | 12.3MiB → 14.0MiB |
| Client folders | 60.3 → 60.0 | 34.2ms → 42.7ms | 15.2MiB → 16.9MiB |
| Registration | 60.7 → 60.7 | 34.6ms → 29.8ms | 16.5MiB → 18.1MiB |

Neither run recorded a frame gap above 32ms; the maximum observed gap was about 16.8ms. Client-folder scripting increased by about 8.5ms across the one-second sample and heap use increased with the shared motion runtime. Three samples do not establish causality, a statistically meaningful speed change, or a universal 60 FPS guarantee. Raw measurements are `.qa/bento/performance-before.json` and `.qa/bento/performance-after.json`.

Reproduce from the repository root with a production frontend running:

```powershell
$env:FACTUSCAN_UI_URL = 'http://localhost:3001' # optional; defaults to port 3000
node scripts/qa-bento-ui.mjs
node scripts/qa-bento-ui.mjs --performance-only --label=after
```

## Changed files

Backend:

- `app/api/router.py`
- `app/modules/dashboard/__init__.py` (new)
- `app/modules/dashboard/router.py` (new)
- `app/modules/dashboard/schemas.py` (new)
- `app/modules/dashboard/service.py` (new)
- `scripts/export_contracts.py`
- `tests/test_dashboard.py` (new)

Frontend paths below are relative to `factu-scan-saas-frontend`:

- `src/app/layout.tsx`
- `src/styles/motion.css` (new)
- `src/lib/motion.ts` (new)
- `src/lib/providers.tsx`
- `src/types/api.ts` (generated contracts)
- `src/components/ui/motion.tsx` (new)
- `src/components/ui/bento.tsx`
- `src/components/ui/skeleton.tsx`
- `src/components/layout/app-shell.tsx`
- `src/components/layout/navigation.tsx`
- `src/features/dashboard/hooks/use-dashboard.ts` (new)
- `src/features/dashboard/format-money.ts` (new)
- `src/features/dashboard/components/dashboard-home.tsx`
- `src/features/dashboard/components/dashboard-charts.tsx` (new)
- `src/features/dashboard/components/dashboard-members.tsx` (new)
- `src/features/invoices/components/invoices-workspace.tsx`
- `src/features/invoices/components/invoice-table.tsx`
- `src/features/invoices/components/invoice-upload.tsx`
- `src/features/invoices/components/invoice-detail.tsx`
- `src/features/invoices/components/status-pill.tsx`
- `src/features/invoices/components/usage-card.tsx`
- `src/features/invoices/hooks/use-invoices.ts`
- `src/features/invoices/hooks/use-invoice-lifecycle.ts`
- `src/features/clients/components/clients-workspace.tsx`
- `src/features/clients/components/client-card.tsx`
- `src/features/clients/hooks/use-clients.ts`
- `src/features/reviews/hooks/use-review.ts`

Repository support files: `scripts/qa-bento-ui.mjs`, `docs/design-system.md`, and this handoff.

## Running the update

The source, local production build, and verified Docker images contain the update. Existing running containers retain their previous bundled code until recreated. From the repository root, use the already-built images:

```powershell
docker compose up -d --wait
```

Then open `http://localhost:3000/dashboard`. Existing data volumes remain in place; this feature adds no database migration. No production data was seeded, deleted, or altered for the dashboard screenshots. End-to-end manual review with the user's actual invoice collection and low-powered mobile hardware remains useful; test-fixture screenshots are not a demonstration of production account data.
