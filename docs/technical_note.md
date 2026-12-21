# Technical Note — Problem Statement 5: Rooftop Solar Adoption Acceleration Platform

**Team:** The Blackouts (Adani University)  
**Members:** Dhruvil Vipul Patel (Team Leader), Jal Alpesh Patel (ML Engineer), Vraj DineshChandra Patel (Backend Developer), Mudra Mehul Patel (LLM Developer), Hetvi Alpesh Patel (Domain Researcher)  
**Event:** Odisha Energy Innovation Hackathon 2027 — Stage 2 Submission  

---

## 1. Objective & Scope

Our platform addresses Problem 5 by combining:
1. **ML Solar Generation Prediction** (`pred_solar_gen_kwh`): predicting billing-period solar generation (`tot_sol_gen_units_kwh`) per `(cons_code, pstng_date_new)` key without target leakage.
2. **Household Solar Advisor**: transparent bill-savings, sizing, payback, and verified **PM Surya Ghar: Muft Bijli Yojana** CFA subsidy calculations using verified **OERC 2025–2026 LT domestic 4-slab energy charges** (or custom flat rate).
3. **Anonymised DISCOM Analytics Dashboard**: monthly/seasonal generation trends, rollout monitoring, circle/division summaries, and actual-vs-predicted validation tracking.
4. **Grounded AI Solar Guidance Assistant**: explains only verified subsidy rules, actual ML metrics, and session advisor outputs; runs offline safely when no LLM API key is configured.

---

## 2. Dataset Audit (`rooftop_solar_monthly.parquet`)

- **Total:** 11,869 rows, 1,100 unique consumers (`Oct 2025 – Sep 2026`), 5 Odisha circles.
- **Official consumer split verified (zero overlap):**
  - `train/`: 8,308 raw rows (8,306 after dropping 2 exact duplicate rows), 770 consumers
  - `val/`: 1,800 rows, 166 consumers (holdout evaluation)
  - `test/`: 1,761 rows, 164 consumers, **1,732 distinct `(cons_code, pstng_date_new)` keys**, **2 empty `pstng_date_new` rows** (kept empty in predictions)
- **Key data findings:**
  - **Zero-inflated target:** 70.2% of `train/` and `val/` rows have `tot_sol_gen_units_kwh = 0.0` (most consumers had net meters installed around April–October 2026).
  - **Withheld columns strictly excluded:** `tot_sol_gen_units_kwh`, `tot_sol_gen_units_kvh`, and `gross_cons_units` (target-derived; matches `import - export + generation` within 0.51 kWh on ~68% of rows).
  - **`sol_inst_pack` quality:** `0.0` on 34.5% (train), 34.1% (val), and 40.4% (test) of rows even when generating; unit unconfirmed in `DATA_DICTIONARY.md`. Treated via a clean `is_zero` indicator rather than true zero capacity.
  - **Existing solar consumers only:** No non-adopters, roof area, weather/irradiance, or tariff-rupee fields exist in the dataset.

---

## 3. Feature Engineering v2 & Leakage Prevention

All **100 features** in `src/features.py` use **strictly test-available columns** computed independently within each split:
- **Current bill energy & physics interactions:** `tot_imp_units_kwh`, `tot_exp_units_kwh`, kVAh columns, `log1p`/`sqrt` transforms, `exp_share_of_energy`, `geom_mean_imp_exp`, `exp_to_imp_ratio`, `net_imp_minus_exp`.
- **Connection & load:** `volt_lvl`, `bill_load`, `sanc_load`, `new_kva_kw_load_md`, load ratios, `exp_per_bill_load`, `exp_per_sanc_load`, `sol_inst_pack` (zero-flagged).
- **Dates, billing interval & lifecycle:** cyclic month encoding, `days_since_net_meter`, `days_since_gen_meter`, `days_since_prev_bill` (`+0.214` corr on active bills), `bill_interval_ratio_30d`, duplicate-key context.
- **Route / MRU types:** `mru_type` (`LTSOL` = 93.3% active vs `0SPP` = 22.3% vs `NSBM` = 13.1% vs `REGULAR` = 0.3%) and `portion_type` (`1SOL`, `2SOL`, `0SPP`, `NSBM`).
- **Non-target consumer history & lags:** pre-solar median/mean/max/std import (96–99% consumer coverage), post-solar export/import stats, sorted lag/lead/rolling-3 `imp` & `exp`, and physics proxy `cons_presolar_imp_median - (import - export)`.

No `val/` or `test/` statistics ever enter `train/`. Hyperparameter & blend selection happen strictly inside `train/` via **5-fold `GroupKFold` grouped by `cons_code`**.

---

## 4. Model Comparison & Results (v1 → v2 Breakthrough)

Metric: **WAPE** (`sum(|y - y_hat|) / sum(|y|)`, lower is better) and **MAE** (kWh).

| Model | CV WAPE % | CV MAE (kWh) | Val WAPE % | Val MAE (kWh) | Val R² |
|---|---:|---:|---:|---:|---:|
| Baseline: Train Mean | 144.17% | 96.75 | 144.13% | 94.47 | -0.000 |
| Baseline: Static `100 kWh/kWp/mo` *(post-meter)* | 132.14% | 88.67 | 79.81% | 52.32 | 0.112 |
| Baseline: Export Only (`tot_exp_units_kwh`) | 43.74% | 29.35 | 44.33% | 29.06 | 0.657 |
| Random Forest (v1, 51 features) | 13.12% | 8.80 | 18.59% | 12.19 | 0.845 |
| Optimal OOF Ensemble (v2, 100 features) | 11.74% | 7.88 | 16.91% | 11.08 | 0.856 |
| Bagged 2S-Residual HGB (5-seed, v3) | 11.82% | 7.93 | **16.62%** | **10.89** | 0.858 |
| 2S-Residual ExtraTrees (v3) | 12.23% | 8.21 | 17.19% | 11.27 | **0.861** |
| 2S-Residual GBR (Huber, v3) | 11.76% | 7.89 | 17.07% | 11.19 | 0.858 |
| **Optimal OOF Ensemble (v3)** ⭐ *(selected by CV)* | **11.62%** | **7.80** | 16.91% | 11.08 | 0.858 |

**v3 upgrades, calibration & temporal validation:**
- **Ablation check:** Adding OOF geo target encoding (`sub_division`/`section`/`division`) slightly degraded CV (`11.82% → 11.88%`) and Val (`16.62% → 16.76%`), so it was cleanly rejected. `TweedieRegressor` blew up on one extreme scaled fold and was removed before blending.
- **Final v3 blend weights (SLSQP fit strictly on OOF CV):** `50.42%` 2S-Residual GBR (Huber) + `32.18%` Bagged 2S-Residual HGB (5-seed) + `15.05%` Extra Trees (Direct) + `2.35%` Two-Stage RF (LogTarget) → **`11.62%` CV WAPE (`7.80 kWh` MAE)** — only **4.62 pts** above the official ~7% floor!
- **Split-Conformal `P10–P90` uncertainty bands (`80%` nominal):** calibrated strictly on OOF residuals (`rel_rad = 0.169`, `zero_rad = 0.01 kWh`); empirical holdout `val/` coverage = **`87.4%` overall, `80.3%` on active solar bills**.
- **Temporal holdout (`Oct 2025–Aug 2026 → Sep 2026`, 858 active rows):** **`23.67%` WAPE** (reflecting transition-month seasonality shift across the 4th active billing month).
- **Full-data refit:** locked v3 architecture refit on **all 936 labeled consumers (`10,106` rows)** to export `outputs/TEAMID_S5_predictions.csv` (exact **1,732 distinct keys**, **2 empty dates kept empty**).

*\*Unconditional `100 × sol_inst_pack` scores 210.58% Val WAPE. Single-stage `HistGradientBoosting(loss="absolute_error")` collapsed to 100.00% WAPE under 70.2% zero-inflation.*

**Key modeling breakthrough — Residual Self-Consumption Formulation (v2 → v3):**
- On active+export bills, `self_consumption = generation - export` is `≥ 0` on **99.51%** of rows and scales monotonically with `tot_imp_units_kwh`. Modeling `P(gen > 0) × (export + self_consumption)` dropped CV WAPE from `13.12%` (v1) → **`11.74%`** (v2) → **`11.62%`** (v3, MAE **`7.80 kWh`**).
- **Historical v2 note:** OOF-optimized v2 ensemble achieved `11.74%` CV / `16.91%` Val (R² `0.856`). Current production **v3** uses `50.42%` 2S-Residual GBR (Huber) + `32.18%` Bagged 2S-Residual HGB (5-seed) + `15.05%` Extra Trees (Direct) + `2.35%` Two-Stage RF (LogTarget) → **`11.62%` CV WAPE (`7.80 kWh` MAE)**.
- **Full-data refit for submission:** After locking architecture & weights from CV, `models/best_model.joblib` (v3) was refit on **all 936 labeled consumers (`train + val`, 10,106 rows, +21.6% more consumers)** to generate final test predictions (`outputs/TEAMID_S5_predictions.csv`, range `0.00 – 723.74 kWh`, mean `69.29 kWh`).
- **Official irreducible floor (Data Guide p. 14):** Repeated `(cons_code, pstng_date_new)` keys create a **~0.07 (7%)** test WAPE floor even for a perfect model (`5.86%` train, `3.87%` val).
- **Error concentration on `val/`:** Top 3 validation consumers drive **`22.0%`** of total absolute error (top 5 drive **`32.6%`**); excluding 6 anomaly accounts (clean `160/166` slice) yields **`11.96%` WAPE (`7.73 kWh` MAE)**.

---

## 5. Submission Readiness & Reproducibility

- Export command (produces exact 1,732 distinct keys, 2 empty dates kept empty, `YYYY-MM-DD` format):
  ```powershell
  .venv\Scripts\python.exe scripts/export_submission.py --team-id <TEAMID>
  ```
- Output validated: `1,732` distinct keys (from `1,761` raw test rows), `0` duplicate keys, `2` empty dates preserved, `0` NaNs, predictions in `[0.00, 723.74]` kWh (mean `69.29` kWh).
- **Data compliance (Data Guide p. 16):** `.gitignore` excludes `statement_5/`, `data/`, `artifacts/`, `outputs/`, `models/*.joblib`, `*.parquet`, and `*.csv`. Only source code, documentation, and aggregate metrics JSON belong in the private GitHub repository.

---

## 6. Known Limitations & Honest Scope Notes

1. **No non-adopter propensity ranking:** Although proposed as a future DISCOM feature in Stage 1, the provided dataset contains **only existing solar consumers** — so we do not fabricate non-adopter propensity scores.
2. **ML vs Prospective Advisor separation:** The ML model estimates metered generation from existing billing/net-meter readings; the Household Advisor estimates prospective generation from user-editable assumptions (`120 kWh/kWp/mo` default) paired with verified **PM Surya Ghar CFA** (`1 kW = ₹30k`, `2 kW = ₹60k`, `3–10 kW = ₹78k` cap) and **OERC 2025–2026 LT domestic 4-slab charges** (`₹2.90 / ₹4.70 / ₹5.70 / ₹6.10`). No Odisha state top-up is assumed.
3. **Human-in-the-loop assistant:** The AI assistant is strictly advisory and grounded in session values and verified rules; it never makes automated decisions or contacts consumers.
