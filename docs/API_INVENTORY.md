# SolarSaathi 2.0 — API Inventory

| Method | Endpoint | Purpose | Status |
|---|---|---|---|
| `GET` | `/api/health` | Process liveness check | Existing |
| `GET` | `/api/ready` | Explicit per-dependency readiness (`train/val/test`, `val_predictions`, `model`, `metrics`, `db`, `llm`, `admin_auth`) | **Adding** |
| `GET` | `/api/overview` | Executive KPIs, monthly trends, submission stats, dynamic v3 insights | Existing (enhanced w/ `distribution` & `last_updated_utc`) |
| `POST` | `/api/advisor/calculate` | Household solar sizing, OERC slabs, PM Surya Ghar CFA, 25-yr cashflow, EMI, explanation | Existing (enhanced w/ bill-only/unit/roof-factor support via payload) |
| `GET` | `/api/advisor/peer-benchmark` | Circle-level real active-bill percentiles (`train + val`) | Existing |
| `GET` | `/api/ml/metrics` | Full `models/model_metrics.json` (baselines, v1–v4, blend weights, time holdout, conformal, error concentration) | Existing |
| `GET` | `/api/ml/dataset-overview` | Real inspected schema, missing counts, duplicates, date range, consumer counts (anonymised) | **Adding** |
| `GET` | `/api/ml/validation` | Validation scatter, residual histogram, regime breakdown, monthly actual vs pred | Existing |
| `GET` | `/api/ml/consumers` | Anonymised list of 166 validation consumers | Existing |
| `GET` | `/api/ml/replay/{anon_id}` | 12-mo billing replay with actual, pred & conformal P10–P90 bands | Existing |
| `POST` | `/api/ml/predict` | Single-record ML inference + P10–P90 + explanation | Existing |
| `POST` | `/api/ml/predict-csv` | Batch CSV inference (`TEAMID_S5_predictions.csv` format, preserves 2 empty dates) | Existing |
| `GET` | `/api/discom/summary` | Circle/month/tariff/phase/heatmap/rollout summary w/ filters (`circles`, `split`, `active_only`, `date_from`, `date_to`) | Existing (enhanced w/ date range & data completeness) |
| `GET` | `/api/discom/anomalies` | Anonymised meter inspection queue (`exp_no_gen`, `high_gen_no_exp`, `ml_residual`) | Existing |
| `GET` | `/api/discom/export` | Download anonymised circle summary CSV | Existing |
| `POST` | `/api/copilot/chat` | Tool-enabled offline TF-IDF + deterministic calc (or grounded cloud LLM w/ prior history & `lang`), returns structured `tool_outputs` | Existing (enhanced) |
| `GET` | `/api/copilot/sessions` | List recent SQLite chat sessions with titles & message counts | **Adding** |
| `GET` | `/api/copilot/history` | Retrieve messages for a `session_id` | Existing |
| `DELETE` | `/api/copilot/history` | Clear/delete a `session_id` | Existing |
| `GET` | `/api/knowledge` | Search/filter curated source-linked Knowledge Hub | Existing (enhanced w/ verification status & doc type filters) |
| `POST` | `/api/simulator/compare` | Multi-usage × multi-capacity comparison | Existing |
| `POST` | `/api/simulator/sensitivity` | Payback sensitivity tornado drivers | Existing |
| `GET` | `/api/simulator/scenarios` | List saved named scenarios (SQLite) | **Adding** |
| `POST` | `/api/simulator/scenarios` | Save/update named scenario (SQLite) | **Adding** |
| `DELETE` | `/api/simulator/scenarios/{scenario_id}` | Delete saved scenario (SQLite) | **Adding** |
| `GET` | `/api/reports` | List saved reports (SQLite) | Existing |
| `POST` | `/api/reports/generate` | Generate & persist report (`household`, `scenario`, `model`, `discom`, `prediction`) | Existing (enhanced w/ `scenario` & section flags) |
| `GET` | `/api/reports/{report_id}/download` | Download print-ready HTML report (PDF via browser Print) | Existing (upgraded print layout) |
| `GET` | `/api/reports/{report_id}/csv` | Download tabular CSV export of report summary | **Adding** |
| `GET` | `/api/admin/status` | System readiness, model, data, knowledge status, privacy, request/error counts | Existing (enhanced) |
| `GET` | `/api/admin/logs` | Recent API request & error logs | Existing |
