# Technical Note — Problem Statement 5: Rooftop Solar Adoption Acceleration Platform

**Project:** SolarSaathi 2.1  
**Team:** The Blackouts (Adani University)  
**Members:** Dhruvil Vipul Patel (Team Leader), Jal Alpesh Patel (ML Engineer), Vraj DineshChandra Patel (Backend Developer), Mudra Mehul Patel (LLM Developer), Hetvi Alpesh Patel (Domain Researcher)  
**Event:** Odisha Energy Innovation Hackathon 2027 — Stage 2 Submission  
**Live Deployment:** Frontend `https://jal15aug.github.io/SolarSaathi/` · Backend `https://solarsaathi.onrender.com`

---

## 1. Objective & Scope

SolarSaathi 2.1 addresses Problem Statement 5 by combining four integrated modules into a production-ready web platform:
1. **ML Solar Generation Prediction (`pred_solar_gen_kwh`):** predicts billing-period solar generation (`tot_sol_gen_units_kwh`) per `(cons_code, pstng_date_new)` key without target leakage.
2. **Household Solar Advisor & 6-Stage Adoption Navigator:** transparent sizing, energy-charge savings, payback, and verified **PM Surya Ghar: Muft Bijli Yojana** CFA calculations driven by the versioned Policy Registry (**OERC FY 2026–27 LT domestic 4-slab energy charges**, `Case Nos. 124, 128, 132 & 136 of 2025`, or custom flat rate).
3. **Anonymised DISCOM Intelligence Dashboard:** monthly/seasonal generation trends, rollout monitoring, circle/division summaries, anomaly tracking, CSV export, and actual-vs-predicted validation views.
4. **Grounded AI Solar Guidance Assistant (Copilot):** combines 11 deterministic calculation tools, TF-IDF Knowledge Hub retrieval, and optional **Gemini API** rephrasing (`GEMINI_API_KEY` + configurable `GEMINI_MODEL`, defaulting safely to offline retrieval when unavailable). Read-only and non-autonomous.

---

## 2. Dataset Audit (`rooftop_solar_monthly.parquet`)

- **Total:** 11,869 raw rows, 1,100 unique consumers (`Oct 2025 – Sep 2026`), 5 Odisha electrical circles.
- **Official consumer-disjoint split verified (zero overlap):**
  - `train/`: 8,308 raw rows (8,306 after dropping 2 exact duplicate rows), 770 consumers
  - `val/`: 1,800 rows, 166 consumers (holdout evaluation)
  - `test/`: 1,761 rows, 164 consumers, **1,732 distinct `(cons_code, pstng_date_new)` keys**, **2 empty `pstng_date_new` rows** (preserved empty in predictions)
- **Key data findings:**
  - **Zero-inflated target:** 70.2% of `train/` and `val/` rows have `tot_sol_gen_units_kwh = 0.0` (active bills jump sharply from 3 in May 2026 to 750 in Jun 2026 after net-meter rollout).
  - **Withheld columns strictly excluded:** `tot_sol_gen_units_kwh`, `tot_sol_gen_units_kvh`, and `gross_cons_units`.
  - **`sol_inst_pack` quality:** `0.0` on 34.5% (train), 34.1% (val), and 40.4% (test) of rows even when generating; handled via an `is_zero` indicator rather than true zero capacity.
  - **Official irreducible WAPE floor (Data Guide p. 14):** Repeated `(cons_code, pstng_date_new)` keys create an irreducible **~0.07 (7.0%)** test WAPE floor even for a perfect model (`5.86%` train, `3.87%` val).
  - **Existing solar consumers only:** No non-adopters, roof area, weather/irradiance, or INR tariff columns exist in the dataset.

---

## 3. Feature Engineering & Leakage Prevention (100 Features)

All **100 features** in `src/features.py` use **strictly test-available columns** computed independently within each split:
- **Current bill energy & physics interactions:** `tot_imp_units_kwh`, `tot_exp_units_kwh`, kVAh columns, `log1p`/`sqrt` transforms, `exp_share_of_energy`, `geom_mean_imp_exp`, `exp_to_imp_ratio`, `net_imp_minus_exp`.
- **Connection & load:** `volt_lvl`, `bill_load`, `sanc_load`, `new_kva_kw_load_md`, load ratios, `exp_per_bill_load`, `exp_per_sanc_load`, `sol_inst_pack` (zero-flagged).
- **Dates, billing interval & lifecycle:** cyclic month encoding, `days_since_net_meter`, `days_since_gen_meter`, `days_since_prev_bill`, `bill_interval_ratio_30d`, duplicate-key context.
- **Route / MRU types:** `mru_type` (`LTSOL`, `0SPP`, `NSBM`, `REGULAR`) and `portion_type` (`1SOL`, `2SOL`, `0SPP`, `NSBM`).
- **Non-target consumer history & lags:** pre-solar median/mean/max/std import, post-solar export/import stats, sorted lag/lead/rolling-3 `imp` & `exp`, and physics proxy `cons_presolar_imp_median - (import - export)`.

No `val/` or `test/` statistics ever enter `train/`. Hyperparameter & SLSQP blend selection happen strictly inside `train/` via **5-fold `GroupKFold` grouped by `cons_code`**.

---

## 4. Model Comparison & Experimental Results (`models/model_metrics.json`)

**Core breakthrough — Two-Stage Residual Self-Consumption Formulation:** On active+export bills, `self_consumption = generation - export` is `≥ 0` on **99.51%** of rows and scales monotonically with `tot_imp_units_kwh`. Modeling `P(gen > 0) × (export + self_consumption)` dropped CV WAPE from `13.12%` (v1) → `11.74%` (v2) → **`11.62%`** (v3, MAE **`7.80 kWh`**).

| Model | CV WAPE % | CV MAE (kWh) | Val WAPE % | Val MAE (kWh) | Val R² |
|---|---:|---:|---:|---:|---:|
| Baseline: Train Mean | 144.17% | 96.75 | 144.13% | 94.47 | -0.000 |
| Baseline: Static `100 kWh/kWp/mo` *(post-meter)* | 132.14% | 88.67 | 79.81% | 52.32 | 0.112 |
| Baseline: Export Only (`tot_exp_units_kwh`) | 43.74% | 29.35 | 44.33% | 29.06 | 0.657 |
| Random Forest (v1, 51 features) | 13.12% | 8.80 | 18.59% | 12.19 | 0.845 |
| Optimal OOF Ensemble (v2, 100 features) | 11.74% | 7.88 | 16.91% | 11.08 | 0.856 |
| Bagged 2S-Residual HGB (5-seed, v3) | 11.82% | 7.93 | **16.62%** | **10.89** | 0.858 |
| 2S-Residual GBR (Huber, v3) | 11.76% | 7.89 | 17.07% | 11.19 | 0.858 |
| 2S-Residual ExtraTrees (v3) | 12.23% | 8.21 | 17.19% | 11.27 | 0.861 |
| Extra Trees (Direct, v3) | 12.51% | 8.39 | 18.16% | 11.91 | 0.844 |
| Two-Stage RF (LogTarget, v3) | 12.57% | 8.44 | 17.67% | 11.58 | 0.850 |
| **Optimal OOF Ensemble (v3)** *(production)* | **11.62%** | **7.80** | 16.91% | 11.08 | 0.858 |
| 2S-Residual Huber Linear (v4 ablation) | 13.62% | 9.14 | 17.69% | 11.60 | **0.868** |
| 2S-Residual MLP Neural (v4 ablation) | 23.16% | 15.54 | 18.27% | 11.97 | 0.846 |
| Hybrid Tree+Linear+MLP (v4 ablation) | 11.60% | 7.79 | 16.86% | 11.05 | 0.859 |

*\*Unconditional `100 × sol_inst_pack` scores 210.58% Val WAPE. Single-stage `HistGradientBoosting(loss="absolute_error")` collapsed to 100.00% WAPE under 70.2% zero-inflation. Production remains locked to `v3` (`104.5 MB` joblib) as the `+0.02 pp` CV delta from v4 did not justify adding neural/linear complexity.*

- **v3 SLSQP blend weights (fit strictly on OOF CV):** `50.42%` 2S-Residual GBR (Huber) + `32.18%` Bagged 2S-Residual HGB (5-seed) + `15.05%` Extra Trees (Direct) + `2.35%` Two-Stage RF (LogTarget). Refit on **936 labeled consumers (`10,106` rows)**.
- **Rejected experiments:** OOF geo target encoding degraded CV (`11.82% → 11.88%`) and Val (`16.62% → 16.76%`); `TweedieRegressor` diverged on an extreme scaled fold.
- **Top features:** `log_exp_kwh` (`0.239`), `sqrt_exp_kwh` (`0.135`), `geom_mean_imp_exp` (`0.098`), `min_imp_exp` (`0.081`), `exp_gt_0` (`0.072`), `tot_exp_units_kwh` (`0.064`), `exp_vs_cons_max` (`0.060`), `rolling3_exp_mean` (`0.044`).
- **Split-Conformal `P10–P90` intervals (`80%` nominal):** **`87.4%`** overall `val/` coverage, **`80.3%`** on active solar bills.
- **Temporal holdout (`Oct 2025–Aug 2026 → Sep 2026`, 858 rows):** `23.67%` WAPE, `40.89 kWh` MAE, `69.19 kWh` RMSE, R² `0.662`.
- **Error concentration (`val/`):** Top 3 consumers drive **`22.0%`** of total absolute error (top 5 drive **`32.6%`**); excluding 6 anomaly accounts (clean `160/166` slice, `1,730` rows) gives **`11.96%` WAPE (`7.73 kWh` MAE)**; normal active (`521` rows) = `11.76%` WAPE.

---

## 5. Architecture, Policy Registry, Security & Deployment

- **Full-Stack Architecture:** React + TypeScript + Tailwind + Recharts (11 routes, EN/HI/OR, light/dark, isolated Demo Mode + 8-step Judge Tour) hosted on **GitHub Pages**; FastAPI + Pydantic + SQLite (`--workers 1`) hosted on **Render**; backup Streamlit UI preserved (`app.py`).
- **Private Google Drive Startup Sync:** `solarsaathi/backend/gdrive_sync.py` uses `drive.readonly` + in-memory `GOOGLE_SERVICE_ACCOUNT_JSON_B64`, matches exact relative folder paths, streams 1 MiB chunks with MD5/size/schema checks and atomic `os.replace`, and executes non-blockingly on Render startup (keeping `outputs/TEAMID_S5_predictions.csv` optional for API operation).
- **Versioned Policy Registry (`9` records, `0` mislabelled homepages):**
  - **OERC LT Domestic Energy Charges (FY 2026–27, v2, published, `2026-04-01 → 2027-03-31`):** `0–50`: ₹2.90 · `51–200`: ₹4.70 · `201–400`: ₹5.70 · `401+`: ₹6.10/kWh; MMFC ₹20/kW/mo; electricity duty excluded (`electricity_duty_included: False`); `Case Nos. 124, 128, 132 & 136 of 2025` (24 Mar 2026), `portal_reference_only`. Historical v1 (FY 2025–26) marked `expired`.
  - **PM Surya Ghar CFA (General States, eff. `2024-02-13`, `verified_official_page`):** `1 kW = ₹30,000`, `2 kW = ₹60,000`, `3–10 kW = ₹78,000` cap (`https://www.myscheme.gov.in/schemes/pmsgmb`).
  - **Odisha State Top-Up:** `under_review` / `pending_official_order`, **`₹0` applied**.
  - **CEA CO₂ Baseline v22.0:** **`0.675 kg CO₂/kWh`** (`https://cea.nic.in/cdm-co2-baseline-database/`, `verified_official_page`).
  - **Odisha Net Metering:** `Order No. OERC-Engg. 02/2022/1448` (27 Nov 2025), conservative `₹0` excess export credit default (`portal_reference_only`).
- **Security & Multi-User Isolation:** Firebase ID token JWT verification, `SOLARSAATHI_ALLOW_GUEST_MODE=false` default in production, per-user SQLite isolation, fail-closed RBAC admin endpoints (`401`/`403`), chunked streaming CSV upload validation (`64 KB` chunks, size/row/column limits → `413`/`400`), and prompt-injection filtering.
- **Grounded AI Copilot:** 11 deterministic tools + TF-IDF Knowledge Hub RAG + optional Gemini API (`GEMINI_API_KEY`, configurable `GEMINI_MODEL`, default `gemini-2.5-flash` in code / `gemini-3.5-flash` family in production) with safe offline fallback.

---

## 6. Verification, Submission Readiness & NDA Compliance

- **Automated validation (`docs/FINAL_READINESS_REPORT.md` + `pytest`):**
  - `17/17` core Python dependencies importable (Python `3.12.10`), `40/40` `.py` files compiled (`py_compile`).
  - `pytest solarsaathi/tests/test_api.py solarsaathi/tests/test_gdrive_sync.py` → **`24 passed, 1 warning`** (`18` API + `6` Drive sync).
  - Legacy Streamlit smoke test (`tests/smoke_test.py`) → **PASS**; Frontend `tsc --noEmit` (`0` errors) & Vite production build → **PASS**.
  - Live Render `/api/ready` verified **`200` (`ready: true`, `6` Drive files synced, AI & Firebase Auth available)**; `scripts/check_repo_safe.py` → **clean**.
- **Submission CSV verified (`outputs/TEAMID_S5_predictions.csv`):**
  - Columns: `cons_code, pstng_date_new, pred_solar_gen_kwh` · **`1,732` distinct keys** (from `1,761` raw test rows) · **`0` duplicates** · **`2` empty dates preserved** · **`0` NaNs** · Range **`0.00 – 723.74 kWh`** (Mean **`69.29 kWh`**).
  - Export command: `.venv\Scripts\python.exe scripts/export_submission.py --team-id <TEAMID>`
- **Data Governance (Data Guide p. 16):** `.gitignore` excludes `statement_5/`, `data/`, `artifacts/`, `outputs/`, `models/*.joblib`, `*.parquet`, `*.csv`, `*.db`, `.env`. Only code, docs, and aggregate metrics belong in the private GitHub repo. All local hackathon datasets and trained `.joblib` artifacts will be permanently deleted by **31 January 2027**.

---

## 7. Known Limitations & Honest Scope Notes

1. **No non-adopter propensity ranking:** Dataset contains existing solar consumers only — no fabricated propensity scores.
2. **ML vs Prospective Advisor separation:** ML predicts metered generation from net-meter billing readings; Household Advisor uses editable engineering assumptions (`120 kWh/kWp/mo` default) for prospective installations.
3. **Bill & policy transparency:** Energy-charge estimate excludes electricity duty and optional rebates unless entered; `₹0` Odisha state top-up applied until an official OREDA/DoE PDF is verified; portal-root references are explicitly labelled `portal_reference_only`.
4. **Human-in-the-loop AI & runtime footprint:** Copilot is strictly advisory (not autonomous). `best_model.joblib` (`104.5 MB` disk) loads to ~`272 MiB` WorkingSet (`360 MiB` peak locally), so Render runs `--workers 1`.
