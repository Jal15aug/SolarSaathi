# SolarSaathi 2.1 — Feature Status Tracker

| Phase / Feature | Status | Verified Via |
|---|---|---|
| Phases 0–2: Backup, design system, Light/Dark, collapsible sidebar, `Ctrl+K` | **Done** | `tsc && vite build` (`2,027` modules) + live Browser QA |
| Phase 3: Command Centre (`#/command`, Navy hero, 5 KPIs, trends, histogram, status) | **Done** | Browser QA + `final_step_188.png` |
| Phase 4: Household Solar Advisor (`#/advisor`, 5-step wizard, **sanctioned load + MMFC/duty/rebates bill breakdown**, auth report download) | **Done** | `pytest` + Browser QA Step 1→5 |
| Phase 5: Solar Adoption Navigator (`#/navigator`, 6 stages, registry-driven values, `Guidance`/`User-Recorded`/`No Live Tracking` tags) | **Done** | `pytest` + Browser QA (`3.7% → 0%`) |
| Phase 6: ML Lab (`#/ml`, 4 tabs, schema, P10–P90, **streaming CSV upload guard**) | **Done** | `pytest` (8 CSV safety cases) + Browser QA |
| Phase 7: DISCOM Intelligence (`#/discom`, 5 circles, comma-param fix, schematic explorer) | **Done** | `pytest` + Browser QA |
| Phase 8: Solar AI Copilot (`#/copilot`, non-autonomous rule-based RAG, registry-driven FY 2026–27, honest unsupported refusal, 11 tools) | **Done** | `pytest` + Browser QA |
| Phase 9: What-If Simulator (`#/simulator`, energy-charge-only disclaimer, sliders, SQLite CRUD) | **Done** | Browser QA |
| Phase 10: Explainable ML (`#/explainable`, global vs local/non-SHAP disclosure, batch-lag disclosure) | **Done** | Browser QA |
| Phase 11: Knowledge Hub (`#/knowledge`, FY 2026–27 OERC entry, drawer, filters, approval API) | **Done** | `pytest` + Browser QA |
| Phase 12: **Versioned Policy Registry** (`7` active published / `9` versioned; OERC FY 2026–27 `v2`, FY 2025–26 `expired`, `odisha_state_topup` `under_review`, strict state machine) | **Done** | `pytest` (swap/future/expiry tests) + live API + Admin UI |
| Phase 13: Readiness Completion Score (checklist-derived %, NOT ML probability) | **Done** | `pytest` + Browser QA |
| Phase 14: Reports (`#/reports`, 6 categories incl. `readiness`, HTML/CSV/print, auth downloads, FY 2026–27 wording) | **Done** | `pytest` + Browser QA |
| Phase 15: Admin Operations Centre (`#/admin`, 4 tabs, guest-mode check, lifecycle buttons, redacted logs) | **Done** | Live `403` closed checks + Browser QA |
| Phase 16: **Security & Auth** (`SOLARSAATHI_ALLOW_GUEST_MODE` default `false`, auto-Bearer, Firebase JWT verify, RBAC, `owner_uid` isolation, rate limit) | **Done** | `pytest` (`401` when disabled + `User A` vs `User B`) |
| Phase 17: **Complete EN / हिन्दी / ଓଡ଼ିଆ i18n** (`LangContext` + central `i18n.ts` wired across **all 11 pages**) | **Done** | `tsc && vite build` + Browser QA EN→HI→OR→EN |
| Phase 18–19: Reconciled docs, clean `error_logs`, `github_upload/` NDA safety | **Done** | `py_compile` `38/38`, `pytest` `17/17`, `smoke_test` `6/6`, `check_repo_safe.py` |
