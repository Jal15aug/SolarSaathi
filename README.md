# SolarSaathi — Intelligent Rooftop Solar Adoption Acceleration Platform

**Odisha Energy Innovation Hackathon 2027 · Problem Statement 5 · Team: The Blackouts (Adani University)**

SolarSaathi combines leakage-free ML solar generation forecasting (**Split-Conformal P10–P90 uncertainty bands**), verified **OERC FY 2025–26 4-slab domestic tariffs**, **PM Surya Ghar CFA subsidies**, anonymised DISCOM anomaly intelligence, and a **Hybrid TF-IDF + Live Calculator AI Copilot**.

---

## Quick Start (Recommended: SolarSaathi React + FastAPI)

**Windows 1-click launcher:** double-click **`run_solarsaathi.bat`** (opens `http://localhost:5173`).

Or manually in two terminals:
```powershell
# Terminal 1 — FastAPI backend (:8000)
.venv\Scripts\python.exe -m uvicorn solarsaathi.backend.main:app --host 127.0.0.1 --port 8000

# Terminal 2 — React + Vite frontend (:5173)
cd solarsaathi/frontend
npm install
npm run dev
```

*(Backup Streamlit dashboard is also available via `run_app.bat` on `http://localhost:8501`.)*

---

## Modules (9 Complete Pages)
1. **Executive Command Centre** — KPIs, monthly rollout charts, 3-minute guided jury demo ribbon.
2. **Smart Household Solar Advisor** — rooftop sq ft constraint checks, real Odisha circle peer benchmark, OERC 4-slab bill breakdown, 1–5 kW comparison, 25-yr value & loan EMI, CEA v22.0 CO₂ offset, printable HTML report.
3. **AI Prediction Laboratory** — full baseline vs ML leaderboard, `~7%` official floor, **Error Concentration Analysis**, **12-Month Anonymised Consumer Replay** (with P10–P90 bands), live single-bill scorer & deduplicating CSV batch scorer.
4. **DISCOM Intelligence** — Circle × Month heatmap, anonymised Meter Anomaly Queue, seasonal import context, CSV export, validation forecast.
5. **Solar AI Copilot** — Hybrid TF-IDF retrieval + live inline parameter calculator (works 100% offline; optional `OPENAI_API_KEY` env var via `.env.example`), SQLite chat history & citations.
6. **Solar Knowledge Hub** — searchable, source-linked policy/tariff/O&M library with verified dates.
7. **What-If Simulator** — multi-usage × multi-capacity comparison + **Payback Sensitivity Tornado Chart**.
8. **Report Generator** — SQLite-persisted downloadable HTML reports (Household, ML, DISCOM, Prediction).
9. **Admin & Health Monitoring** — live API latency, model status, dataset checks, SQLite request/error logs.

Includes an **English / ଓଡ଼ିଆ (Odia)** language toggle in the top header.

---

## Reproducible ML Pipeline & Privacy
```powershell
.venv\Scripts\python.exe scripts/inspect_data.py        # Stage 1 audit
.venv\Scripts\python.exe -u scripts/train_model_v3.py   # Multi-seed residuals + time holdout
.venv\Scripts\python.exe -u scripts/finalize_v3_blend.py # Clean OOF blend + conformal P10-P90
.venv\Scripts\python.exe scripts/export_submission.py --team-id YOUR_TEAM_ID
.venv\Scripts\python.exe -m pytest solarsaathi/tests/test_api.py -v
.venv\Scripts\python.exe scripts/check_repo_safe.py     # NDA safety check
```

**Data rules (Data Guide p. 16):** Never commit `statement_5/`, `outputs/`, `artifacts/`, `models/*.joblib`, `*.db`, `*.parquet`, or `*.csv`. See [docs/technical_note.md](docs/technical_note.md), [docs/presentation.html](docs/presentation.html), and [docs/demo_script_3min.md](docs/demo_script_3min.md).
