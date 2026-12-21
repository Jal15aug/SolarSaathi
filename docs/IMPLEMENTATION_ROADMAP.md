# SolarSaathi 2.1 — Implementation Roadmap (Completed Checkpoint)

All Master Build & Final Quality Pass tasks are implemented inside the existing React + TypeScript + FastAPI + SQLite + Scikit-learn codebase (Streamlit backup preserved at `app.py`).

- [x] Phases 0–4: Backup, design system, shell, Command Centre, 5-step Household Advisor.
- [x] Phase 5: 6-stage Solar Adoption Navigator (`adoption.py`, `SolarAdoptionNavigator.tsx`) reading dynamically from Policy Registry with `guidance` / `user_recorded` / `official_status_unavailable` task badges.
- [x] Phases 6–11: ML Lab (4 tabs, incremental chunked CSV guard), DISCOM Intelligence, Solar AI Copilot (non-autonomous rule-based RAG, FY 2026–27 registry grounding, honest unsupported refusals), What-If Simulator, Explainable ML, Knowledge Hub (FY 2026–27 OERC update).
- [x] Phase 12: Policy Registry upgraded to true single source of truth — FY 2026–27 OERC `v2` active, FY 2025–26 `v1` expired, `pm_surya_ghar_special_cfa` & `pm_surya_ghar_loan_info` separated, `odisha_state_topup` held in `under_review`, strict lifecycle state machine (`draft -> under_review -> verified -> published -> expired -> archived`), future/expired exclusion.
- [x] Phase 13–15: Readiness Completion Score, 6 report categories (FY 2026–27 + energy-charge-only wording, auth blob downloads), 4-tab Admin Operations Centre with exact `allowed_next_statuses` actions and guest-mode warning.
- [x] Phase 16: `SOLARSAATHI_ALLOW_GUEST_MODE` (default `false` in production, `true` in local `.env`), `require_personal_access` (`401` when disabled), Firebase JWT verifier, `owner_uid` SQLite isolation, rate limit (`429`), incremental CSV byte/row/col/content validation.
- [x] Phase 17: Central `src/lib/i18n.ts` + `src/context/LangContext.tsx` wired across **all 11 pages** (English, हिन्दी, ଓଡ଼ିଆ).
- [x] Phase 18–19: Reconciled all 8 audit/test/security/policy/deployment docs; `py_compile 38/38`, `pytest 17/17`, `smoke_test 6/6`, `tsc && vite build 0 errors`, `11/11` browser routes `PASS`, `error_logs` cleared (`0` rows).

### Optional Post-Hackathon Next Steps
1. Enable Email/Password + Google Sign-In and add `127.0.0.1` in Firebase Console Authorized domains; add admin email(s) to `.env` `SOLARSAATHI_ADMIN_EMAILS`.
2. Ingest an official OREDA/DoE Odisha state top-up PDF notification (if active) through `draft -> under_review -> verified -> published`.
3. Migrate local SQLite to managed Postgres for multi-instance cloud hosting.
4. Have a native Odisha energy specialist proofread Hindi/Odia phrasing for secondary table headers and policy prose.
5. Add real district GeoJSON polygons, weather/irradiance, and non-adopter billing data when supplied by Odisha DISCOMs.
