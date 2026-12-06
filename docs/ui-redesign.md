# FactuScan UI redesign

FactuScan now uses a purple Bento design system: white panels on a neutral canvas, fine borders, compact controls, and a persistent desktop sidebar. The existing Next.js, Tailwind, Base UI, React Query, and French localization remain in use. No dependency, backend, API contract, role, OCR rule, or billing rule was changed.

## Architecture and scope

The frontend uses the Next.js App Router with separate authentication and dashboard route groups. Feature components consume the existing API through React Query. Shared controls live in `src/components/ui`, with application wrappers in `src/components/ui/soft`. Those wrapper exports remain compatible with all existing consumers; their visual treatment is now flat and bordered. Neumorphic shadow tokens and depth treatments have been removed. The single remaining inset paint fills browser autofill backgrounds and does not create a depth effect.

The redesign covers:

| Screen | Treatment |
| --- | --- |
| Dashboard | Responsive 12-column Bento grid, four API-backed counts, recent documents, monthly quota, folders, review action |
| Invoices | Upload action, filter toolbar, compact table, semantic status badges, pagination, loading/error/empty states |
| Invoice details | Shared surfaces and controls across original preview, split review, extracted fields, history, and OCR text |
| Client folders | Searchable responsive grid, creation dates, labeled rename/delete icon actions, existing dialogs |
| Upload | Tinted drop zone, visible formats and limits, existing file selection, progress, validation and folder selection |
| Review queue | Consistent filter controls, table, status badges and pagination |
| Exports | Consistent selection panel, form controls and download actions |
| Team | Shared tabs, members, invitations, incoming invitations, and API key controls |
| Login and registration | Bordered authentication panels, brand typography, readable fields and browser autofill |
| Accept invitation | Shared authentication surfaces, fields, buttons and feedback |
| Received invitations | Shared application shell, invitation panels and actions |
| Plans and appearance | Consistent dialogs, bordered options, theme-aware cards and controls |

There were no separate settings, billing, or administration routes to add. Organization switching, notification actions, plan access, and logout remain available. Logout now lives in the labeled account menu. Mobile navigation uses the existing accessible sheet primitive. Desktop navigation keeps labels visible, so it does not require icon-only tooltips.

## Data accuracy

Dashboard counts use the existing invoice list API's `total`, including its existing `status` filter. Counts cover all invoices, validated invoices, pending OCR, and failed processing. Recent documents use the existing first page. Folder count comes from the existing client endpoint; page usage and remaining allowance come from the usage endpoint. No processing trend, financial total, or client invoice count was inferred from a partial page. No decorative chart or production mock data was added.

## Design tokens

The complete token definitions, dark mode, and saved accent compatibility are in `factu-scan-saas-frontend/src/styles/tokens.css`. `globals.css` maps these tokens to Tailwind and Base UI rather than declaring a competing palette.

| Token | Light default | Dark default |
| --- | --- | --- |
| Canvas `--background` | `#F5F5F7` | `#11121A` |
| Card `--surface` | `#FFFFFF` | `#1B1D29` |
| Secondary surface | `#EBEBEF` | `#272A39` |
| Text | `#111827` | `#F0F1F7` |
| Secondary text | `#626B7A` | `#ADB3C7` |
| Border | `#E5E7EB` | `#34384A` |
| Input border | `#D2D6DF` | `#50566B` |
| Brand | `#6D28D9` | `#C4B5FD` |
| Brand hover/text | `#5B21B6` | `#DDD6FE` |
| Primary button | `#6D28D9` | `#6D28D9` |
| Button pressed | `#4C1D95` | `#5B21B6` |
| Success text | `#047857` | `#6EE7B7` |
| Warning text | `#925400` | `#FCD34D` |
| Error text | `#DC2626` | `#FDA4AF` |
| Information | `#2563EB` | `#93C5FD` |

The brand tint mixes 9% of the active brand with the card surface. Card corners are 20px, default control corners 12px, grid gaps 20px, and card padding 20px on small screens / 24px otherwise. Shared interaction duration is 180ms. Card shadow is `0 2px 6px rgb(17 24 39 / 3%)`; dark cards have no shadow. Popovers use a separate restrained overlay shadow. Existing DM Sans and Plus Jakarta Sans fonts remain, with tabular numerals for data.

Saved pink, green, sky, gold, and violet appearances remain supported. The legacy `blue` identifier now represents the default FactuScan purple, preserving stored preferences without a migration.

## Reusable components

New `KpiCard` and `EmptyState` components live in `src/components/ui/bento.tsx`. Existing `SoftCard`, `SoftButton`, and `SoftInput` wrappers now implement the shared surface/control system. The same tokens restyle tabs, textareas, native selects, dropdowns, dialogs, progress indicators, skeletons, and the existing Base UI primitives. Navigation, invoice tables, status pills, usage cards, upload zones, folder cards, and the account menu share the same visual rules.

## Modified files

All paths below are relative to the repository root.

Frontend styles and primitives:

- `factu-scan-saas-frontend/src/styles/tokens.css`
- `factu-scan-saas-frontend/src/app/globals.css`
- `factu-scan-saas-frontend/src/components/ui/bento.tsx` (new)
- `factu-scan-saas-frontend/src/components/ui/soft/soft-card.tsx`
- `factu-scan-saas-frontend/src/components/ui/soft/soft-button.tsx`
- `factu-scan-saas-frontend/src/components/ui/soft/soft-input.tsx`
- `factu-scan-saas-frontend/src/components/ui/dialog.tsx`
- `factu-scan-saas-frontend/src/components/ui/textarea.tsx`

Layout and features:

- `factu-scan-saas-frontend/src/components/layout/app-shell.tsx`
- `factu-scan-saas-frontend/src/components/layout/navigation.tsx`
- `factu-scan-saas-frontend/src/components/layout/appearance-button.tsx`
- `factu-scan-saas-frontend/src/lib/appearance.ts`
- `factu-scan-saas-frontend/src/features/dashboard/components/dashboard-home.tsx`
- `factu-scan-saas-frontend/src/features/auth/components/auth-layout.tsx`
- `factu-scan-saas-frontend/src/features/invoices/components/invoices-workspace.tsx`
- `factu-scan-saas-frontend/src/features/invoices/components/invoice-table.tsx`
- `factu-scan-saas-frontend/src/features/invoices/components/status-pill.tsx`
- `factu-scan-saas-frontend/src/features/invoices/components/usage-card.tsx`
- `factu-scan-saas-frontend/src/features/invoices/components/invoice-upload.tsx`
- `factu-scan-saas-frontend/src/features/clients/components/clients-workspace.tsx`
- `factu-scan-saas-frontend/src/features/clients/components/client-card.tsx`

Regression checks and handoff:

- `scripts/qa-bento-ui.mjs` (new)
- `scripts/check-auth-ui.mjs`
- `scripts/qa-layout-lifecycle.mjs`
- `scripts/qa-team-workflow.mjs`
- `scripts/qa-received-invitations.mjs`
- `scripts/qa-themes.mjs`
- `docs/ui-redesign.md` (new)

## Verification and screenshots

Run lint, type checking and the production build from `factu-scan-saas-frontend`:

```powershell
npm.cmd run lint
npx.cmd tsc --noEmit
npm.cmd run build
```

All three checks passed. The build needs access to Google Fonts, as before. The installed Next.js 16.4.3 build reports an existing security advisory; it completed successfully on retry after the advisory interrupted the first finalization. A dependency security upgrade remains a separate follow-up.

With the frontend running on port 3000, run these checks from the repository root:

```powershell
node scripts/check-auth-ui.mjs --appearance-only
node scripts/qa-bento-ui.mjs
```

The authentication check passed normal, focused, and forced browser-autofill text readability under a dark OS preference, and the existing root redirect. The Bento browser suite uses isolated CDP responses only inside its headless Edge session. It never changes application API code or database records. Authenticated screenshots contain named visual-test fixtures, not production account data.

Browser results and screenshots are stored in `.qa/bento/`, including `results.json`, desktop/mobile routes, upload, dark theme, navigation, plans and team tabs. Historical screenshots under `.qa/` show the previous design; they use different sample content and are not pixel-identical baselines:

- Before authentication: `.qa/auth-desktop.png`; after: `.qa/bento/register-1440.png`.
- Before invoice review: `.qa/invoice-detail-desktop.png`; after: `.qa/bento/invoices-invoice-0-1440.png`.
- New overview: `.qa/bento/dashboard-1440.png`, `.qa/bento/dashboard-390.png`.

The browser suite passed all checks with no uncaught browser exceptions. Its layout matrix covers all 11 routes at 320, 390, 768, 1024, and 1440px, with visible form-label checks and horizontal overflow assertions. Data tables scroll within their containers. Mobile navigation, the account menu, folder search, dark mode, plans, team tabs, reduced motion, and empty/error states passed their dedicated checks. Semantic text and primary buttons meet 4.5:1 contrast on card surfaces across all 12 saved appearance combinations.

Accessibility improvements include a skip link, visible focus outlines, labeled icon actions, active-route semantics, text-plus-icon statuses, existing Base UI dialog/menu keyboard handling, and reduced-motion rules. These checks are targeted verification, not a full WCAG conformance audit or a screen-reader certification.

## Remaining limits

The local API's PostgreSQL readiness check timed out on port 5432. Database-backed end-to-end registration, uploads, OCR processing, corrections, invitation delivery, downloads, and subscription activation were therefore not revalidated. Their code and API contracts remain intact. The existing integration scripts were updated for new colors, flat tabs, the sidebar, and account-menu logout; their database-dependent flows still need a healthy local stack.

The supplied attachment contained the written redesign brief but no reference image. The implementation follows the brief's layout and visual requirements. No extra pages, global search, fabricated analytics, or new dependencies were introduced.
