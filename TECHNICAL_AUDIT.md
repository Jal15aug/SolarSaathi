# SolarSaathi — Stage 2 Technical Audit Report

**Project:** SolarSaathi 2.1 (Odisha Energy Innovation Hackathon 2027 · Problem Statement 5)  
**Team:** The Blackouts (Adani University)  
**Audit Date:** 21 Dec 2026  
**Scope:** End-to-end audit of codebase, environment, ML pipeline, official submission file, domain formulas, API contracts, all 9 frontend modules, legacy Streamlit backup app, and submission documentation (preserving existing working architecture).

---

## 1. Executive Summary

SolarSaathi 2.1 is structurally sound, reproducible, and NDA-safe. No fabricated metrics, hidden target leakage, or raw consumer IDs were found in source code or repo documentation. The audit identified **10 concrete issues (A1–A10)**—2 `HIGH`, 6 `MEDIUM`, and 2 `LOW`—covering dependency completeness, minimal CSV batch upload handling, launcher diagnostics, stale v2 metric/version text, overstated AI wording, Demo Ribbon tab routing, report parameter parity, non-causal lag documentation, and an HTML5 `step`/`min` validation mismatch in the Live Scorer form. All code and documentation fixes (`A1–A8`, `A10`) were applied with zero architectural rewrites; `A9` is explicitly documented as a batch-scoring design limitation below.

---

## 2. Findings Register

| ID | Severity | Area | Finding | Root Cause | Status |
|---|---|---|---|---|---|
| **A1** | HIGH | Environment | `requirements.txt` missed FastAPI backend & test dependencies (`scipy`, `fastapi`, `uvicorn`, `pydantic`, `python-multipart`, `requests`, `pytest`, `httpx`). | File was originally generated for the standalone Streamlit v1 app only. | Fixed |
| **A2** | HIGH | ML Batch API | Minimal 4-column batch CSV uploads (`cons_code, pstng_date_new, tot_imp_units_kwh, tot_exp_units_kwh`) crashed inside `src/features.py` with `KeyError`. | Feature builder accessed optional metadata columns directly (`df[col]`) instead of `df.get(col, default)`. | Fixed & regression-tested |
| **A3** | MEDIUM | Launcher | `run_solarsaathi.bat` lacked prerequisite checks, Python package import verification, and backend readiness polling. | Early prototype launcher assumed pre-installed environment and used a blind sleep. | Fixed |
| **A4** | MEDIUM | Backend API | `solarsaathi/backend/services.py` hardcoded stale v2 text in `get_overview_payload()["insights"]` (`16.75%` / `11.74% CV`, `"v2 ensemble"`), plus `"v2"` defaults and `"SolarSaathi 2.0"` footer in HTML reports. | Insight strings were not dynamically derived from `models/model_metrics.json` and `monthly` aggregates after upgrading to v3. | Fixed |
| **A5** | MEDIUM | Trust / Copy | Overstated wording in `copilot_engine.py`, `src/ai_assistant.py`, and `docs/presentation.html` (`"zero hallucination"`, `"Anti-Leakage Guarantee"`). | Promotional wording overstated deterministic controls; optional LLM mode and real-world inputs require honest framing. | Fixed |
| **A6** | MEDIUM | Docs / UI Labels | Stale v1/v2 metrics and version labels across `ReportGenerator.tsx`, `config.py`, `docs/demo_script_3min.md`, `docs/pitch_deck_outline.md`, `docs/technical_note.md`, `docs/presentation.html`, and `docs/solarsaathi_2_architecture.md`. | Documentation lagged behind the v3 blend and SolarSaathi 2.1 release. | Fixed |
| **A7** | MEDIUM | Frontend UX | Demo Ribbon step `02 Consumer Replay` navigated to Prediction Laboratory's default `Model Leaderboard` tab instead of `Consumer Replay`. Step `01` compared CV `11.6%` to Val `79.8%` rather than apples-to-apples Val `16.9%` vs `79.8%`. | `App.tsx` did not pass an `initialTab` prop to `PredictionLab.tsx`. | Fixed |
| **A8** | MEDIUM | Domain / Parity | Household Advisor did not explicitly state the conservative `₹0/kWh` default excess export credit in `oerc_slabs` mode; `ReportGenerator.tsx` omitted `export_tariff_inr_per_kwh`, degradation, escalation, and loan fields when building household reports. | Assumption text and report payload omitted optional fields present in `AdvisorResult`. | Fixed |
| **A9** | LOW | ML Scope (Doc) | `src/features.py` includes non-causal same-consumer features (`next_imp_kwh`, `next_exp_kwh`, `days_to_next_bill`, centered `rolling3_*`). | Designed for Problem 5 batch billing-period scoring where the full 12-month split table is available. | Documented (by design; do not break v3) |
| **A10** | MEDIUM | Frontend UX | Live Single Scorer inputs `Billed Load (kW)` (`2`) and `Sanctioned Load (kW)` (`3`) failed native HTML5 form validation on default submit (`min={0.1} step={0.5}` only accepted `.1` / `.6` values). Caught during final browser QA. | Mismatched `min` and `step` attributes in `PredictionLab.tsx`. Also updated `"Random Forest v2"` label on the feature chart. | Fixed |

---

## 3. ML Pipeline & Official Compliance Audit

### 3.1 Target, Keys, Split Isolation & Leakage Check
- **Dataset:** `statement_5/{train,val,test}/rooftop_solar_monthly.parquet` (11,869 raw billing records, 1,100 solar consumers, Oct 2025 – Sep 2026).
- **Target column:** `tot_sol_gen_units_kwh` | **Prediction column:** `pred_solar_gen_kwh` | **Submission keys:** `(cons_code, pstng_date_new)`.
- **Consumer-level overlap:** `train ∩ val = 0`, `train ∩ test = 0`, `val ∩ test = 0` (`770 / 166 / 164` consumers).
- **Forbidden columns checked:** `tot_sol_gen_units_kwh`, `tot_sol_gen_units_kvh`, and `gross_cons_units` — `0` forbidden columns present in the `100` engineered features.
- **Model selection discipline:** Architecture, hyperparameter tuning, SLSQP blend weights, and Split-Conformal P10–P90 calibration radii were fit strictly inside `train/` using 5-fold `GroupKFold` grouped by `cons_code`. Only after locking v3 was the final bundle refit on `train + val` (`936` consumers, `10,106` rows) for test inference.
- **Inference determinism:** Verified identical predictions across repeated runs and exact row-order invariance against `outputs/TEAMID_S5_predictions.csv` (`max_abs_diff = 0.000000000000`).

### 3.2 Honest Separation of Evaluation Regimes (Verified from `models/model_metrics.json`)

| Evaluation Regime | Metric Scope | Result | Interpretation |
|---|---|---|---|
| **Baselines** | Train Mean | `144.17% CV / 144.13% Val` | Trivial constant benchmark |
| **Baselines** | Static `100 kWh/kWp/mo` (post-meter) | `132.14% CV / 79.81% Val` *(raw `210.58%` Val)* | Why flat rules fail on real bills |
| **Baselines** | Export Only (`tot_exp_units_kwh`) | `43.74% CV / 44.33% Val` | Ignores self-consumption |
| **5-Fold GroupKFold CV** *(model selection)* | `Optimal OOF Ensemble (v3)` | **`11.62% WAPE (7.80 kWh MAE)`** | Unseen consumers inside `train/` (770 homes) |
| **Holdout Validation (`val/`)** *(recomputed)* | `Optimal OOF Ensemble (v3)` | **`16.91% WAPE (11.08 kWh MAE, RMSE 47.54, R² 0.858)`** | Unseen consumers in official `val/` (166 homes) |
| **Best Single Model (`val/`)** | `Bagged 2S-Residual HGB (5-seed)` | **`16.62% WAPE (10.89 kWh MAE, R² 0.858)`** | Logged transparently alongside ensemble |
| **Clean Slice (`val/`, 160/166 homes)** | Excludes 6 anomaly accounts | **`11.96% WAPE (7.73 kWh MAE)`** | Diagnostic only — NOT headline score |
| **Temporal Holdout** *(future month)* | `Oct 2025–Aug 2026 → Sep 2026` (858 active rows) | **`23.67% WAPE (40.89 kWh MAE, R² 0.662)`** | Reflects seasonal shift on active-only month |
| **Split-Conformal P10–P90** (`80%` nominal) | `val/` coverage | **`87.4% overall / 80.3% active`** | Calibrated strictly on OOF CV residuals |
| **Official Irreducible Floor** | Duplicate `(cons_code, pstng_date_new)` keys | **`~7.0%`** *(Data Guide p. 14; `5.86%` train, `3.87%` val)* | Noise floor even for an oracle |

> **Important Note on Logged v4 Experiment:** `scripts/train_model_v4.py` logged a `Hybrid Tree+Linear+MLP (v4)` blend (`11.60%` CV / `16.86%` Val, `R² 0.859`) and `2S-Residual Huber Linear` (`R² 0.868`). Because v4 stayed within the `0.02`-pt promotion tolerance of v3, production intentionally kept **`Optimal OOF Ensemble (v3)`** (`models/best_model.joblib`).

### 3.3 Non-Causal Lag Feature Disclosure (Finding A9)
`src/features.py` computes same-consumer forward-looking/centered window features (`next_imp_kwh`, `next_exp_kwh`, `days_to_next_bill`, `rolling3_*(center=True)`) using **only test-available input columns** (zero target leakage). This is valid for the official Problem 5 batch-scoring task where all 12 months exist in `test/`, **but is NOT strictly causal for real-time forecasting of an open billing month before the subsequent bill arrives**. A future online deployment should replace those columns with strictly backward-looking lags.

### 3.4 Official Submission File Audit (`outputs/TEAMID_S5_predictions.csv`)
- Raw test rows: `1,761` → Distinct `(cons_code, pstng_date_new)` keys: **`1,732`** (exact match).
- Columns: `["cons_code", "pstng_date_new", "pred_solar_gen_kwh"]` (exact match).
- Missing keys: `0` | Extra keys: `0` | Duplicate keys: `0` | Key order match: **`True`**.
- Empty `pstng_date_new` rows preserved: **`2 / 2`**.
- `NaN` / `inf` / negative predictions: **`0`**.
- Prediction distribution: min `0.00` kWh, mean `69.2912` kWh, max `723.7396` kWh.

---

## 4. Domain Calculation Audit

| Rule / Factor | Source | Verification |
|---|---|---|
| **PM Surya Ghar CFA (Residential)** | MNRE / PIB / myScheme.gov.in | 1 kW = ₹30,000 · 2 kW = ₹60,000 · 3–10 kW = ₹78,000 cap. Non-residential = ₹0. No Odisha state top-up assumed. |
| **OERC FY 2026–27 LT Domestic Slabs** | OERC Common Retail Supply Tariff Order FY 2026–27 (`24 Mar 2026`, eff. `2026-04-01 → 2027-03-31`) | 0–50 @ ₹2.90 · 51–200 @ ₹4.70 · 201–400 @ ₹5.70 · 401+ @ ₹6.10/kWh. Fixed MMFC `₹20/kW/mo` separated when sanctioned load supplied; electricity duty & rebates (`₹0.10/kWh` prompt, `4%` digital, `₹10` e-bill) excluded. Historical FY 2025–26 `v1` marked `expired` in `policy_registry`. |
| **Excess Export Credit** | `src/solar_advisor.py` | In `oerc_slabs` mode, defaults conservatively to `₹0.00/kWh` unless user sets a net-metering rate (now explicitly surfaced in `assumptions`). |
| **Grid Emission Factor** | CEA CO₂ Baseline v22.0 (FY 2025–26) | `0.675 kg CO₂/kWh` all-India weighted average; tree equivalence (`~21 kg/yr`) flagged as illustrative. |
| **Simple Payback & Sizing** | `src/solar_advisor.py` | Default yield `120 kWh/kWp/mo` and `₹60,000/kW` are editable assumptions; payback excludes loan interest, maintenance, and inverter replacement. Explicitly **not** guaranteed savings or guaranteed subsidy eligibility. |

---

## 5. Security, Privacy & NDA Compliance Audit

- **Secrets management:** Zero hardcoded API keys; `OPENAI_API_KEY`, `FIREBASE_PROJECT_ID`, `SOLARSAATHI_ADMIN_EMAILS`, and `SOLARSAATHI_ALLOW_GUEST_MODE` (default **`false`**) read strictly from runtime environment / gitignored `.env` (`.env.example` contains placeholders only).
- **Access Control & Uploads:** Personal-data endpoints enforce `require_personal_access` (`401` when guest mode is off); admin endpoints enforce `require_admin` (`403`); CSV uploads stream in `64 KB` chunks with byte/row/col/content limits (`413`/`400`); SQLite records are isolated by verified `owner_uid`.
- **Note:** This audit report covers the initial Stage 2 findings (`A1–A10`); subsequent Policy Registry, Auth, Incremental Upload, i18n, and 11-page Browser QA verification results are reconciled in `TEST_RESULTS.md`, `docs/POLICY_REGISTRY_GUIDE.md`, and `docs/SECURITY_IMPLEMENTATION.md`.
- **Data protection (Data Guide p. 16):** `.gitignore` excludes `statement_5/`, `outputs/`, `artifacts/`, `models/*.joblib`, `*.parquet`, `*.csv`, `*.db`, `tools/`, `node_modules/`, `dist/`, and `.env`.
- **Anonymisation:** UI displays `Consumer-XXXX` / `ValConsumer-XXX` identifiers; no raw `SOL0000xxx` account numbers or fabricated GPS locations appear in UI tables, charts, or repository documentation.
- **Safety posture:** Solar AI Copilot is strictly read-only and advisory (offline rule-grounded TF-IDF + calculator fallback when no LLM key is set); never submits portal applications or contacts consumers automatically.
