# SolarSaathi 2.0 — UI Redesign Summary

**Completed:** 21 Dec 2026  
**Backup Snapshot:** `backups/pre_redesign_20261221/` (`42` files, gitignored)  
**Legacy Backup Preserved:** Streamlit app (`app.py`, `src/pages/*.py`, `run_app.bat`) untouched.

---

## 1. Exact Design System Implemented
- **Colours (Light):** Canvas `#F5F7FA`, Surface `#FFFFFF`, Secondary `#EEF2F6`, Navy `#102A43`, Deep Navy `#0B1F33`, Solar Amber `#F5A623`, Warm Yellow `#FFC857`, Solar Green `#16865B`, Teal `#148A8A`, Text `#172B4D` / `#52647A` / `#8190A5`, Border `#E3E9F0`.
- **Colours (Dark, class-based):** Canvas `#0B1220`, Surface `#111C2E`, Secondary `#162338`, Border `#22314A`.
- **Typography:** `Inter` primary, `Noto Sans Oriya` fallback, `JetBrains Mono` with `.tabular-nums`.
- **Shared Components (`solarsaathi/frontend/src/components/ui.tsx`):** `Badge`, `Button` (`primary`/`secondary`/`tertiary`/`destructive` + spinner), `Card`, `PageHeader`, `StatCard`, `ChartCard`, `Tabs`, `Skeleton`/`LoadingState`, `ErrorBanner`, `EmptyState`, `ServiceStatusDot`, `FormField`, `Modal`, `Drawer`, `ExplainabilityBox`, `ToastProvider`/`useToast`.
- **Charts (`src/lib/chartTheme.ts`):** Theme-aware Recharts grids, axes, tooltips, and units across all 10 pages.

## 2. Application Shell (`AppShell.tsx`, `CommandPalette.tsx`, `App.tsx`)
- Expanded `248px` / collapsed `76px` sidebar persisted in `localStorage`, mobile drawer auto-closing on navigation.
- 4 sections, 10 routes: **Workspace** (`Command Centre`, `Household Advisor`, `Solar AI Copilot`), **Intelligence** (`ML Lab`, `DISCOM Intelligence`, `What-If Simulator`, `Explainable ML`), **Resources** (`Knowledge Hub`, `Reports`), **Administration** (`Admin & Health`).
- `64px` top header with breadcrumbs, **`Ctrl/Cmd + K` Global Search / Command Palette** (filters routes + queries `/api/knowledge`), live **`/api/ready`** status pill, **EN / हिन्दी / ଓଡ଼ିଆ** selector, and **Light / Dark** toggle.
- Hash routing (`#/command`, `#/advisor`, etc.) preserves the active page across browser refresh.

## 3. All 10 Redesigned Pages
1. **Command Centre (`ExecutiveCommandCentre.tsx`):** Deep navy hero with rooftop/energy-flow SVG (`Understand Solar. Make Smarter Energy Decisions.`), refresh w/ timestamp + CSV export, 5 KPI cards, 8/4 Monthly Trend + real Active Bill Distribution histogram, clickable `Solar Intelligence` insight cards, and honest `/api/ready` System Status panel.
2. **Household Solar Advisor (`HouseholdAdvisor.tsx`):** Full **5-step guided wizard** (`Details → Usage [bill/kWh/both] → Rooftop [sq ft/sq m, type, orientation, shading] → Preferences → Recommendation`), hero system card, financial breakdown, bill comparison bar, 3-option table (Smaller / Recommended / Larger), peer benchmark, 4 result tabs, expandable `Why are we recommending this system?`, print/report/simulator/copilot actions.
3. **ML Lab (`PredictionLab.tsx`):** 4 tabs (`Dataset Overview` live schema table, `Model Performance` leaderboard + scatter + residual hist + monthly + importance, `Prediction Explorer` single/batch CSV scorer, `Model Monitoring` readiness + Sep '26 time holdout + 12-mo consumer replay).
4. **Explainable ML (`ExplainableML.tsx` — New Page):** Blend weights donut, Global Feature Importance with explicit non-causation/non-SHAP warning, `What influenced this prediction?` record inspector, regime error table, and non-causal batch-lag disclosure.
5. **DISCOM Intelligence (`DiscomIntelligence.tsx`):** Date-range + circle + split + active-only filters, sorted circle bar chart, interactive **Odisha Service-Circle Explorer** (5 real circles with honest missing-GeoJSON notice), heatmap, anonymised anomaly queue, field completeness & tariff/phase mix.
6. **Solar AI Copilot (`SolarAICopilot.tsx`):** 3-pane desktop layout (conversations list w/ search/delete, chat stream w/ welcome screen & **structured tool output cards**, context/citations panel), copy & feedback controls, provider mode badge.
7. **What-If Simulator (`WhatIfSimulator.tsx`):** 2-column layout with sliders + numeric readouts, **Named Scenario CRUD** (`add/rename/duplicate/remove/reset`) + **SQLite persistence**, savings/payback charts, sensitivity tornado, and comparison table.
8. **Knowledge Hub (`KnowledgeHub.tsx`):** Search bar, category pill filters, publisher/doc-type/verification metadata cards, and clickable **Detail Drawer**.
9. **Reports (`ReportGenerator.tsx`):** 5 categories (incl. `Scenario Comparison`), custom title, SQLite persistence, **HTML**, **CSV**, **Print-PDF** (`@media print` stylesheet), and **Copy summary**.
10. **Admin & Health (`AdminMonitoring.tsx`):** `/api/ready` dependency matrix, dataset/model status, knowledge verification table, request/error logs, and **protected write controls gated by `SOLARSAATHI_ADMIN_TOKEN`**.

## 4. Bugs Caught & Fixed During Live QA
1. **Stale Vite Tailwind watcher (white-on-white & non-switching dark mode):** Restarted Vite cleanly so `darkMode: "class"` and all new tokens compiled. Confirmed both Light and Dark mode render cleanly with crisp contrast.
2. **DISCOM `"Electrical Circle,Cuttack"` comma-splitting bug (HTTP 400 `nan`):** Switched to repeated `circles=` query parameters across `main.py`, `api.ts`, and `DiscomIntelligence.tsx`, guarded empty slices in `services.py`, and added regression test in `test_api.py`.
3. **Hero SVG caption clipping:** Right-aligned `"Odisha · 5 Utility Circles"` (`textAnchor="end"`).
4. **Initial `/api/ready` race during restart:** Added automatic retry (2×) + `onRefreshReadiness` hook from Command Centre Refresh button.
