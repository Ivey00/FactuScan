# FactuScan — Neumorphic Design System (v1)

> Historical specification. The application now uses the [Bento design system](ui-redesign.md) and [motion and analytics system](motion-and-analytics.md). Follow those documents and `src/styles/tokens.css` for current work; do not reintroduce the shadows described below.

## Purpose and scope
Build a professional, accessible accounting SaaS with a cool-grey soft-neumorphic visual identity. Apply this system consistently to authentication, dashboard, invoice upload, invoice review, client folders, team management, subscription usage, VAT rules, and exports. This document is a visual/interaction specification, not a substitute for the professor's functional requirements.

## Foundations
- Appearance preferences now support light/dark mode and six accent colors through
  the palette button. The following foundation colors describe the default light
  appearance; see [appearance controls and verification](appearance.md).
- Global light background: `#E0E5EC`. Cards and form surfaces use the same base material; avoid pure-white cards.
- Primary text: `#3D4852`; secondary text: `#596574` (verify contrast for every size); accent: `#6C63FF`; hover accent: `#5850E6`; success: `#247F78`; warning: `#946200`; error: `#B83D52`.
- Use Plus Jakarta Sans for headings and DM Sans for body through `next/font/google`, with system fallbacks.
- Spacing: 4px base scale; page max width 1280px; cards 24–32px radius; controls 12–16px radius; minimum interactive target 44×44px.
- All layout responsive: 1 column on mobile, progressively 2–4 columns on larger screens. Per the user's navigation adjustment, use a sticky top navbar with a top-opening mobile menu.
- Use clear readable financial tables: prioritize alignment, whitespace, and subtle row dividers over heavy shadows; right-align money; use tabular numbers.

## Shadow tokens
Define reusable CSS custom properties and Tailwind utilities/classes; do not repeat complex shadow literals in every component.
```css
:root {
  --surface: #E0E5EC;
  --text: #3D4852;
  --muted: #596574;
  --accent: #6C63FF;
  --success: #247F78;
  --shadow-raised: 9px 9px 16px rgba(163,177,198,.65), -9px -9px 16px rgba(255,255,255,.60);
  --shadow-raised-sm: 5px 5px 10px rgba(163,177,198,.60), -5px -5px 10px rgba(255,255,255,.55);
  --shadow-inset: inset 6px 6px 10px rgba(163,177,198,.60), inset -6px -6px 10px rgba(255,255,255,.55);
  --shadow-inset-deep: inset 10px 10px 20px rgba(163,177,198,.65), inset -10px -10px 20px rgba(255,255,255,.60);
}
```
Use raised shadow for main cards/buttons, inset shadow for fields/active states. Do not apply shadows to every nested element. Focus rings must be visible and not rely on shadow alone.

## Components and interaction
- Build reusable `SoftCard`, `SoftButton`, `SoftInput`, `SoftSelect`, `SoftBadge`, `SoftStatCard`, `PageHeader`, `EmptyState`, `StatusPill`, `ConfirmDialog`, and `AppShell` wrappers; prefer composing shadcn/ui/Base UI primitives for accessibility.
- Use Lucide icons consistently (20–24px). Icons supplement, never replace, status text.
- Buttons: primary violet; secondary same-surface raised; disabled clearly distinguishable; focus-visible outline 2px violet with offset.
- Inputs: inset wells, clear labels, visible validation errors and helper text; don't rely on placeholder alone.
- Navigation: sticky top navbar, responsive top-opening mobile menu, clear active item, keyboard navigation and hierarchical breadcrumbs. Keep the same surface, fonts, colors and shadow tokens.
- Tabs: same-surface raised container, inset selected tab, visible focus, minimum 44px targets. Use Base UI semantics and keyboard navigation; let tab lists scroll horizontally on small screens. Preserve unsaved review values while switching panels.
- Toasts: Sonner; use concise status/error messages, never silently swallow failures.
- Motion: 150–300ms ease-out hover/press transitions; respect `prefers-reduced-motion`. Avoid constant floating animations on operational pages.
- PDF review: desktop split-pane document preview and editable extraction form; on mobile use separate Document and Vérification tabs. Group identity, amounts and validation in review tabs to reduce page length. Keep document readable, allow zoom, show field confidence and validation messages without color-only encoding.
- Tables: sticky header if useful, search/filter/sort/pagination as needed, skeleton/loading/empty/error states, horizontal scroll on small screens.

## Page-level specifications
1. Authentication: sign in, registration, invitation acceptance; uncluttered centered form.
2. Dashboard: monthly page usage, invoices by status, recent uploads, clear upload CTA, useful charts only when real data exists.
3. Invoices: upload PDF/images, select client folder, list with processing statuses, detail and review links.
4. Review queue: original document next to extracted fields, confidence per field, failed checks, save corrections, revalidate, validate.
5. Clients: organization-scoped client folders and associated invoices.
6. Organization settings: members/invitations, VAT rates, API keys, subscription plan/usage (role-appropriate).
7. Exports: CSV of validated invoices with filters and transparent eligibility.
8. Platform administration: protected super-admin interface; never expose tenant data to normal users.

## Accessibility and internationalization
- Target WCAG 2.2 AA; test contrast instead of assuming values are compliant. Use semantic HTML, keyboard focus, labels, aria attributes when necessary, error announcements, and sufficient touch targets.
- UI copy can start in French; keep strings centralized for future localization. Use French/Moroccan accounting labels: HT, TVA, TTC, ICE, MAD.
- Format amounts and dates using locale-aware formatting; never rely on formatted strings for arithmetic.

## Implementation constraints
- Existing stack: Next.js App Router, TypeScript, Tailwind v4, shadcn/ui with Base UI and Nova preset.
- Define design tokens in `src/styles/tokens.css` (or existing global stylesheet) and reusable components in `src/components/ui/soft/`; do not rewrite all shadcn source files unnecessarily.
- Use `next/font/google`; no need for extra font npm packages.
- Do not add an unrelated design system, paid UI kit, or massive component library.
- Verify responsive behavior, keyboard access, loading/error states, and screenshot consistency for each key page.

## Explicit anti-patterns
No flat generic SaaS theme; no bright white cards; no heavy neumorphic shadows on dense tables; no color-only statuses; no illegible low-contrast text; no giant page components; no fake live metrics in final flows; no excessive animation; no business logic in visual components.
