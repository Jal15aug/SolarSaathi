# SolarSaathi 2.0 → 2.1 — Pre-Redesign Project Audit

**Audit Date:** 21 Dec 2026  
**Workspace:** `c:\Users\patel\Downloads\Hackathon`  
**Backup Snapshot:** `backups/pre_redesign_20261221/` (`42` source/config files copied; `git` is not installed locally)

---

## 1. Existing Stack & Architecture

| Layer | Technology | Path | Status |
|---|---|---|---|
| **Frontend** | React 18.3, TypeScript 5.7, Vite 6.4, Tailwind CSS 3.4, Recharts 2.15, Lucide React | `solarsaathi/frontend/` | Working; needs complete UX/layout redesign, dark theme, collapsible sidebar, command palette, Explainable ML page, 5-step advisor, 3-pane copilot |
| **Backend** | Python 3.12, FastAPI 0.115, Pydantic v2, Uvicorn, SQLite | `solarsaathi/backend/` | Working; needs `.env` loading, `/api/ready`, `/api/ml/dataset-overview`, multi-session copilot history & structured tool outputs, saved scenarios, CSV report export, admin auth gate |
| **ML Pipeline** | Pandas, NumPy, SciPy, Scikit-learn 1.6.1, Joblib | `src/`, `scripts/`, `models/` | Verified v3 Optimal OOF Ensemble (`11.62%` CV / `16.91%` Val WAPE, `80.3%` active P10–P90, `23.67%` Sep '26 time holdout, `1,732` distinct test keys) |
| **Domain Engines** | Verified OERC FY 2025–26 slabs, PM Surya Ghar CFA, CEA CO₂ v22.0 | `src/solar_advisor.py`, `src/ai_assistant.py` | Verified & reused directly (never replaced with hardcoded frontend math) |
| **Backup UI** | Streamlit app | `app.py`, `src/pages/` | Preserved untouched as standalone backup (`run_app.bat`) |
| **Testing** | Pytest, TestClient, `smoke_test.py`, `tsc`, Vite build | `solarsaathi/tests/test_api.py`, `tests/smoke_test.py` | Passing (`11/11` pytest, `6/6` smoke tests) |

## 2. Visual & Functional Gaps Identified (Pre-Redesign)

1. **Application Shell:** Fixed non-collapsible sidebar (`256px`), no URL hash persistence across refresh, no dark theme, no `Ctrl/Cmd+K` global search/command palette, header lacked readiness/refresh/breadcrumb/Hindi support.
2. **Command Centre:** Over-bright emerald badge hero & static 3-col cards; lacked generation distribution chart, refresh button with timestamp, and true per-service readiness panel (`/api/ready`).
3. **Household Solar Advisor:** Single tall vertical form dumping 13 fields together; lacked the 5-step guided wizard, bill-only/kWh/both toggle, roof unit/type/orientation/shading assessment, 3-option comparison card, and collapsible `Why are we recommending this system?`.
4. **ML Lab & Explainable ML:** Combined leaderboard/replay/diagnostics in one page with no live **Dataset Overview schema table** and no dedicated **Explainable ML** transparency page.
5. **DISCOM Intelligence:** Circle/anomaly analytics worked well, but lacked an interactive **Odisha Service-Circle Explorer** with explicit missing-GeoJSON honesty banner, date-range filter, and data-quality completeness summary.
6. **Solar AI Copilot:** Single hardcoded session (`solarsaathi-default`), no left conversation history sidebar, no right context panel, no structured tool result cards, no copy/feedback controls, and no conversation history sent to LLM.
7. **What-If Simulator:** Comma-separated text inputs felt technical; lacked interactive sliders, named scenario CRUD (`add/rename/duplicate/remove/save`), SQLite persistence, and before/after bill comparison chart.
8. **Knowledge Hub:** Basic grid with no category cards, detail drawer, verification status filter, or featured resource layout.
9. **Reports:** Simple generate buttons; lacked section toggles, preview, scenario-comparison report type, CSV export, print-ready PDF styling, and copy summary.
10. **Admin & System Health:** Lacked `/api/ready` split checks (`train/val/test`, `val_predictions`, `model`, `DB`, `LLM`), dataset schema summary, knowledge approval table, and explicit `SOLARSAATHI_ADMIN_TOKEN` guard.
11. **Environment & Config:** `.env` was never auto-loaded into `os.environ` by `config.py`; frontend API base URL was hardcoded to `"/api"` instead of reading `VITE_API_BASE_URL`.
