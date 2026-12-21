# SolarSaathi 2.1 — Reliability & Security Audit

**Audit Date:** 21 Dec 2026 (Reconciled after Final Quality, Policy & Security Pass)

## 1. Readiness & Environment Loading
- **Stdlib `.env` Loader (`solarsaathi/backend/config.py`):** Loads `PROJECT_ROOT/.env` safely without overriding OS environment variables.
- **`SOLARSAATHI_ALLOW_GUEST_MODE`:** Defaults strictly to **`false`** (production fail-closed). Enabled (`true`) only inside local gitignored `.env` for offline hackathon demonstration.
- **`/api/health` vs `/api/ready`:** `/api/health` reports liveness; `/api/ready` checks `train/val/test` Parquet files, `val_predictions.parquet`, `best_model.joblib`, `model_metrics.json`, `TEAMID_S5_predictions.csv`, SQLite DB, AI provider, Firebase Auth verifier, **Guest Access Mode** (`warning` when enabled), and Admin Write Auth. Returns `503` if required artifacts are missing.

## 2. Backend Validation, Uploads & Error Handling
- Strict Pydantic v2 schemas validate inputs, `sanctioned_load_kw`, `as_of_date` ISO format, and bounds.
- **Incremental CSV Streaming Guard (`/api/ml/predict-csv`):** Reads in `64 KB` chunks, aborts immediately on `MAX_UPLOAD_MB` (`413`), enforces `MAX_CSV_ROWS=10000`, `MAX_CSV_COLS=40`, UTF-8 decoding, non-empty checks, required columns, numeric energy checks, and duplicate-key handling (`8/8` pytest cases pass).
- Repeated `circles=` query parameters prevent comma-in-name filtering failures (`"Electrical Circle,Cuttack"`).
- **Operational Error Logs:** The 2 historical pre-fix `nan` rows in `solarsaathi_mvp.db` were cleared; current `error_logs` count is **`0`**.

## 3. Policy Registry & Financial Integrity
- All calculators, Copilot, Adoption Navigator, Simulator, and Reports read strictly from `policy_registry.get_active_policy_map()` (`published` only, excluding expired and future-dated records).
- Active **OERC FY 2026–27** tariff (`v2`, `2026-04-01 → 2027-03-31`) supersedes expired FY 2025–26 (`v1`). Unverified `odisha_state_topup` stays `under_review` (`₹0` applied).
- Bill calculations explicitly separate **energy charge** from **fixed MMFC (`₹20/kW/mo`)**, **electricity duty**, and **rebates** — never calling energy charge alone an exact total bill or guaranteed saving.

## 4. Known Remaining Limitations (Honest Disclosure)
1. **Single-instance local SQLite:** Multi-instance cloud deployment should migrate to managed PostgreSQL.
2. **Optional Firebase Admin Setup:** Live Google/Email+Password sign-in requires enabling providers & adding `127.0.0.1` in Firebase Console (`solarsaathi-dbd95`) and populating `SOLARSAATHI_ADMIN_EMAILS` in local `.env`.
3. **Dataset scope:** Existing rooftop-solar consumers only (no non-adopters, district GeoJSON polygons, or weather/irradiance).
4. **ML explainability & drift:** Batch lag/lead features are retrospective (non-causal for open-month live forecasting); per-record SHAP values and PSI/KS drift alerts are not bundled.
5. **AI operating mode:** Runs deterministically offline (`Offline TF-IDF Retrieval + Deterministic Tools (rule-based, not autonomous)`) unless `OPENAI_API_KEY` or `OLLAMA_BASE_URL` is configured.
6. **Odisha state top-up:** No direct official OREDA/DoE Odisha order PDF has been ingested yet, so state top-up remains `under_review` (`₹0` applied).
