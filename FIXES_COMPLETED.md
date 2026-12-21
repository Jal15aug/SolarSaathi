# SolarSaathi — Fixes Completed Log

**Project:** SolarSaathi 2.1 (Odisha Energy Innovation Hackathon 2027 · Problem Statement 5)  
**Team:** The Blackouts (Adani University)  
**Date:** 21 Dec 2026

All fixes preserve the existing React + TypeScript + FastAPI + SQLite + Scikit-learn architecture (and Streamlit backup app). No trained model weights (`models/best_model.joblib`) or official test predictions (`outputs/TEAMID_S5_predictions.csv`) were altered.

---

## Audit Fixes (`A1–A10`)

| ID | Issue | Files Modified | Exact Change | Verification |
|---|---|---|---|---|
| **A1** | Missing backend/test deps in `requirements.txt` | `requirements.txt` | Added `scipy>=1.12`, `fastapi>=0.115,<0.116`, `uvicorn>=0.30`, `pydantic>=2.9,<2.11`, `python-multipart>=0.0.10`, `requests>=2.31`, `pytest>=8.3,<9.0`, `httpx>=0.27,<0.29` alongside existing ML and Streamlit dependencies. | `15/15` package imports OK |
| **A2** | Minimal 4-col batch CSV crashed with `KeyError` | `src/features.py`, `solarsaathi/tests/test_api.py` | Replaced direct optional-column indexing with `df.get(col, default)` in feature builder; added `test_ml_predict_minimal_4col_csv_batch`. | `pytest` `11/11 PASS`; exact `0.000000000000` max diff vs `TEAMID_S5_predictions.csv` |
| **A3** | Bare Windows launcher without checks or readiness probe | `run_solarsaathi.bat` | Added checks for `.venv`, `models/best_model.joblib`, `models/model_metrics.json`, portable/system `node`, `node_modules`, and backend Python imports, plus a 15-second `/api/health` readiness loop and `SolarSaathi 2.1` banner. | Reviewed end-to-end; clean `.bat` syntax |
| **A4** | Hardcoded stale v2 overview insight & report footer | `solarsaathi/backend/services.py` | Computed rollout surge and ML insight strings dynamically from `monthly` and `models/model_metrics.json` (v3, best single model, P10–P90 coverage); updated defaults to `"v3"` and HTML report footer to `"SolarSaathi 2.1"`. | Live `GET /api/overview` + browser QA confirmed exact dynamic v3 text |
| **A5** | Overstated AI/leakage phrasing | `solarsaathi/backend/copilot_engine.py`, `src/ai_assistant.py`, `docs/presentation.html` | Replaced `"zero hallucination"` → `"rule-grounded"`, `"zero hallucinations"` → `"rule-grounded explanations"`, and `"Anti-Leakage Guarantee:"` → `"Anti-Leakage Controls:"`. | Live copilot probe + browser QA confirmed `"rule-grounded"` badge |
| **A6** | Stale v1/v2 metrics & version labels | `solarsaathi/backend/config.py`, `solarsaathi/frontend/src/pages/ReportGenerator.tsx`, `docs/demo_script_3min.md`, `docs/pitch_deck_outline.md`, `docs/technical_note.md`, `docs/presentation.html`, `docs/solarsaathi_2_architecture.md` | Updated API metadata to `SolarSaathi 2.1 API` (`2.1.0`), Report Generator card to `v3 CV/Val WAPE`, and synced all docs to verified v3 metrics (`11.62%` CV, `16.91%` Val, `16.62%` Bagged 2S-Res HGB, `80.3%` active P10–P90, `23.67%` Sep '26 time holdout, `11.96%` clean-160 slice, submission range `0.00–723.74 kWh`, mean `69.29 kWh`). Added audit note header to original v2 architecture doc. | Browser QA confirmed `v3` card; regex scan clean |
| **A7** | Demo Ribbon step `02` opened wrong ML tab; CV/Val comparison mixed | `solarsaathi/frontend/src/App.tsx`, `solarsaathi/frontend/src/pages/ExecutiveCommandCentre.tsx`, `solarsaathi/frontend/src/pages/PredictionLab.tsx` | Added `mlInitialTab` navigation prop so step `02 Consumer Replay` opens Prediction Laboratory directly on the `replay` tab; updated step `01` subtitle to apples-to-apples `"16.9% vs 79.8% static"`. | Browser QA confirmed direct jump to `ValConsumer-026` replay chart |
| **A8** | Unstated `₹0` excess export default; incomplete household report payload | `src/solar_advisor.py`, `solarsaathi/frontend/src/pages/ReportGenerator.tsx` | Explicitly disclosed conservative `₹0.00/kWh` excess export credit default in `oerc_slabs` mode and added non-guarantee note; passed `export_tariff_inr_per_kwh`, `degradation_pct_per_year`, `tariff_escalation_pct_per_year`, `loan_interest_pct`, and `loan_tenure_years` when generating household HTML reports. | Browser QA verified assumption text and persisted `#5` report row |
| **A9** | Non-causal lag feature scope | `TECHNICAL_AUDIT.md` | Documented clearly that `next_*` / centered `rolling3_*` features use only test-available inputs (zero target leakage) and are valid for Problem 5 batch scoring, though not causal for open-month real-time forecasting. | No code change (preserves v3 parity) |
| **A10** | Live Single Scorer HTML5 validation failure on defaults (`2`, `3`) | `solarsaathi/frontend/src/pages/PredictionLab.tsx` | Changed `Billed Load (kW)` and `Sanctioned Load (kW)` inputs from `step={0.5} min={0.1}` to `step={0.1} min={0.1}` so integer defaults submit cleanly; updated feature chart heading to `"Top 15 Feature Importances (Tree Model)"`. | `tsc && vite build` (5.27s) + browser QA confirmed instant HTTP `200` (`211.79 kWh`) |

---

## Earlier Stabilisation Fixes (Pre-Audit Baseline Preserved)

- **Windows Application Control compatibility:** Pinned `scikit-learn>=1.5,<1.7` (`1.6.1`), switched launchers to `.venv\Scripts\python.exe -m streamlit` / `uvicorn` / `pytest`, and added `"overrides": { "rollup": "npm:@rollup/wasm-node@4.35.0" }` in `solarsaathi/frontend/package.json`.
- **Zero-inflated modeling & calibration:** Upgraded single-stage GBR/HGB (which collapsed to 100% WAPE) to Two-Stage Residual Self-Consumption ensembles (`v3`), removed unstable `TweedieRegressor`, rejected geo target encoding via CV ablation, and calibrated Split-Conformal `P10–P90` intervals (`80.3%` active coverage).
- **Official submission compliance:** Added `predict_submission_keys()` to deduplicate `1,761 → 1,732` distinct `(cons_code, pstng_date_new)` keys while keeping the `2` empty dates empty.
- **Privacy & NDA safeguards:** `.gitignore` blocks datasets, outputs, artifacts, `.joblib` weights, `.db` files, `tools/`, and `.env`; `scripts/check_repo_safe.py` validates staged uploads in `github_upload/`.
