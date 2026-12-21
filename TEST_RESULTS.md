# SolarSaathi 2.1 — Reconciled Test Results

**Project:** SolarSaathi 2.1 (Team: The Blackouts, Adani University)  
**Executed:** 21 Dec 2026 · Windows 11 / PowerShell 5.1  
**Runtime Versions:** **Python 3.12.10** (`pytest-8.4.2`) · **Node.js v22.24.0** (`Vite v6.4.6`)  
**Dataset & Model Availability:** Local `statement_5/{train,val,test}/rooftop_solar_monthly.parquet`, `artifacts/val_predictions.parquet`, `models/best_model.joblib`, `models/model_metrics.json`, and `outputs/TEAMID_S5_predictions.csv` present locally (gitignored).  
**Rule:** Every number below comes strictly from an actually executed command or browser verification in this session.

---

## 1. Execution Summary Matrix

| Check | Exact Command / Method | Result | Details |
|---|---|---|---|
| Python Syntax Compilation | `.venv\Scripts\python.exe -c "... py_compile ..."` | **PASS** | `38/38` `.py` files compiled (`0` errors) |
| Backend Integration Tests | `.venv\Scripts\python.exe -m pytest solarsaathi\tests\test_api.py -v` | **PASS** | **`17` discovered · `17` passed · `0` failed** (`1` non-blocking Starlette `BlockingPortal` deprecation warning, `13.49s`) |
| Legacy Streamlit Smoke Tests | `.venv\Scripts\python.exe tests\smoke_test.py` | **PASS** | **`6/6` passed** (`Optimal OOF Ensemble (v3)`, `1,761 → 1,732` distinct keys, `2` empty dates preserved) |
| Frontend TypeScript & Prod Build | `npx tsc --noEmit ; npm run build` *(inside `solarsaathi\frontend`)* | **PASS** | **`0` errors** · `2,027` modules transformed · built in `15.30s` *(re-run after final `AppShell.tsx` footer string fix — see Section 4)* |
| Live API Probes | `http://127.0.0.1:5173/api/...` | **PASS** | `/api/ready` (`ready_offline_ai`, `guest=True` via local `.env`), `/api/policies/active` (`7` active incl. OERC FY 2026–27 `v2`, `odisha_state_topup` excluded while `under_review`), `/api/advisor/calculate` (`verified_policy`, `energy=1420`, `fixed=60`, `cfa=78000`), `/api/admin/logs` **`403`**, `/api/admin/policies` **`403`** |
| Live 11-Page Browser QA | Webview browser on `http://127.0.0.1:5173/` (`1280×800`, Light mode) | **PASS** | **`11/11` routes PASS** (incl. **Solar Adoption Navigator** & **Explainable ML**), `0` console errors, `0` failed HTTP (`>= 400`). Found 1 minor footer copy string (`OERC FY 2025–26` in `AppShell.tsx`) — fixed immediately afterward |
| Error Log Cleanup | SQLite check on `solarsaathi\solarsaathi_mvp.db` | **PASS** | Cleared 2 historical pre-fix `nan` rows; `0` rows remaining in `error_logs` |
| NDA / Repo Safety Bundle | `scripts\build_github_upload.py` + `scripts\check_repo_safe.py` | **PASS** | Refreshed after doc & copy edits (see Section 5) |

---

## 2. Backend Pytest Suite (`17/17 PASSED`)

Command: `.venv\Scripts\python.exe -m pytest solarsaathi\tests\test_api.py -v`  
*(No blocked tests; `1` upstream Starlette `anyio.abc.BlockingPortal` warning.)*

1. `test_health` — `PASSED`
2. `test_overview` — `PASSED` (`1,100` consumers, `12` months, `1,732` keys, `2` empty dates)
3. `test_advisor_valid_and_roof_constraint` — `PASSED` (`₹78,000` CFA, `2.0 kW` roof cap)
4. `test_advisor_invalid_inputs` — `PASSED` (`422` negative usage, `400` zero flat tariff)
5. `test_ml_metrics_validation_and_predict` — `PASSED` (`1,800` val rows, 4 regimes, non-negative prediction)
6. `test_ml_predict_csv_batch` — `PASSED` (official schema columns, 25 test rows)
7. `test_ml_predict_minimal_4col_csv_batch` — `PASSED` (minimal 4-col CSV, empty date preserved)
8. `test_discom_and_anomalies` — `PASSED` (`936` consumers, 5 circles, `Electrical Circle,Cuttack` comma-param regression, `Consumer-XXXX` masking)
9. `test_copilot_and_knowledge` — `PASSED` (`₹78,000` CFA, citations, SQLite history, OERC search)
10. `test_simulator_reports_and_admin` — `PASSED` (`6` scenarios, HTML report persistence/download, admin status)
11. `test_v21_peer_replay_and_sensitivity` — `PASSED` (Cuttack peer benchmark, `166` val consumers, replay, `4` sensitivity factors, composite prompt)
12. `test_readiness_dataset_overview_sessions_scenarios_and_admin_gate` — `PASSED` (`/api/ready`, schema overview, sessions, scenario CRUD, CSV export, `403` admin gate, `401`/`503` `/api/auth/me`)
13. `test_policy_registry_adoption_navigator_and_two_user_isolation` — `PASSED` (FY 2026–27 `v2` active, `odisha_state_topup` excluded, `User A` vs `User B` isolation, strict lifecycle blocking direct `published` creation and `draft -> published`, `draft -> under_review -> verified -> published -> archived` + audit log, knowledge review, `official_tracking_integrated=False`)
14. `test_policy_registry_drives_advisor_expiry_future_and_bill_breakdown` — `PASSED` (`energy_charge_only`, `complete_bill_available=False`, `fixed_charge_before_inr=60.0` at `3 kW × ₹20`, `2027-06-01` → `illustrative_fallback`, future CFA `2029-01-01` ignored, active CFA `v3` `₹82,000` applied immediately then archived back to `₹78,000`)
15. `test_guest_mode_disabled_blocks_personal_endpoints` — `PASSED` (`SOLARSAATHI_ALLOW_GUEST_MODE=false` → `401` on all 8 personal-data routes; `200` on public aggregate/calculator endpoints)
16. `test_csv_upload_incremental_safety_cases` — `PASSED` (empty `400`, binary non-UTF-8 `400`, missing cols `400`, non-numeric `400`, dup-key dedup `200`, oversized streaming abort `413`, too many rows `400`, excessive cols `400`)
17. `test_copilot_unsupported_question_and_fy2627_consistency` — `PASSED` (Mars weather refusal `"don't have verified"`, mode includes `"not autonomous"`, OERC response cites `FY 2026–27` + `₹20/kW`)

---

## 3. All 11 Browser-Verified Routes (`http://127.0.0.1:5173/`)

| Route | Status | Verified Details |
|---|---|---|
| `#/command` | **PASS** | Navy hero (`OERC FY 2026–27`), 5 KPIs, charts, insights, readiness panel. *(Static footer `FY 2025–26` caught & fixed to `FY 2026–27` in `AppShell.tsx`.)* |
| `#/advisor` | **PASS** | Step 2 Sanctioned Load `3 kW` + `OERC FY 2026–27`; Step 5 Navy Hero + `Energy-Charge Estimate ₹1,420 → ₹0`, `Fixed Charge (MMFC, NOT offset): ₹60/mo`, duty/rebates `Excluded`, `Start My Solar Journey` → `#/navigator` |
| `#/navigator` | **PASS** | Linked `3 kW`, `Guidance` / `User-Recorded` / `No Live Tracking` badges, save (`3.7%`, `1/27`) → reset (`0%`, `0/27`) |
| `#/copilot` | **PASS** | Mars weather honest refusal + `"rule-based, not autonomous"` mode; OERC FY 2026–27 + `₹20/kW/mo`; test session deleted |
| `#/ml` | **PASS** | All 4 tabs (`Dataset Overview`, `Model Performance`, `Prediction Explorer`, `Model Monitoring`) |
| `#/explainable` | **PASS** | Top-15 Global Feature Importance, Ensemble Weights donut, inspector, Regime Error table, non-causal/non-SHAP disclosure |
| `#/discom` | **PASS** | 5 circles, `Odisha 5-Circle Schematic Explorer`, `Anomaly Queue` |
| `#/simulator` | **PASS** | Energy-charge-only disclaimer banner, sliders, 3 scenarios, charts |
| `#/knowledge` | **PASS** | `OERC Odisha LT Domestic Tariff Order (FY 2026–27)` card & search |
| `#/reports` | **PASS** | All 6 report categories rendered cleanly |
| `#/admin` | **PASS** | `Guest Access Mode` dev warning, `Policy Registry` (`7` active / `9` versioned incl. FY 2026–27 `v2`, special-category, loan), `Logs (Admin Only)` redaction guard |

**Multilingual Check (`EN → हिन्दी → ଓଡ଼ିଆ → EN`):** **PASS** verified across Command Centre, Household Advisor, Solar Adoption Navigator, Explainable ML, and Admin & Health.

**Verified Screenshot:** `browser_evidence/8d03d6f0-1e2a-45c8-b4ce-cfe33f121ac8/final_step_188.png` (Command Centre Light mode, `0` console errors, `0` failed HTTP).

---

## 4. Minor Follow-Up Fix After Browser QA
- Updated static footer string in `solarsaathi/frontend/src/components/AppShell.tsx` (`FY 2025–26` → `FY 2026–27`), comment in `HouseholdAdvisor.tsx`, and backup Streamlit assistant copy in `src/ai_assistant.py`. Rebuilt frontend and re-ran `build_github_upload.py` + `check_repo_safe.py` right after.

---

## 5. Required Core Dependencies (`requirements.txt`)
`pandas`, `numpy`, `scipy`, `scikit-learn==1.6.1`, `joblib`, `pyarrow`, `plotly`, `streamlit`, `requests`, `fastapi`, `uvicorn`, `pydantic`, `python-multipart`, `google-auth>=2.35`, `rsa>=4.9`, `pytest`, `httpx`.
