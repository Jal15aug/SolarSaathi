# SolarSaathi 2.1 — Deployment & Run Guide

## 1. Local Windows Launch (Recommended)
1. Ensure `.venv` is installed (`python -m venv .venv; .venv\Scripts\python.exe -m pip install -r requirements.txt`).
2. Copy `.env.example` to `.env`. For **local demo without requiring Firebase sign-in**, set `SOLARSAATHI_ALLOW_GUEST_MODE=true`. *(Production deployments MUST leave this `false`!)*
3. Double-click **`run_solarsaathi.bat`** — starts FastAPI (`http://127.0.0.1:8000`) with `/api/health` polling and React/Vite (`http://127.0.0.1:5173`), opening the web app.
4. **Backup Streamlit UI:** Double-click `run_app.bat` (`http://localhost:8501`).

## 2. Environment Variables (`.env.example`)
| Variable | Purpose | Production Default |
|---|---|---|
| `SOLARSAATHI_ALLOW_GUEST_MODE` | Allow unauthenticated local guest access to personal routes | **`false`** *(fail closed `401`)* |
| `FIREBASE_PROJECT_ID` | Firebase Auth JWT verification (Google public certs; no JSON key) | *(empty → auth disabled)* |
| `SOLARSAATHI_ADMIN_EMAILS` | Comma-separated verified emails granted `admin` role | *(empty)* |
| `SOLARSAATHI_ANALYST_EMAILS` | Comma-separated verified emails granted `analyst` role | *(empty)* |
| `SOLARSAATHI_ADMIN_TOKEN` | Optional admin header token (`X-Admin-Token`) | *(empty → disabled)* |
| `OPENAI_API_KEY` / `OPENAI_MODEL` | Optional grounded cloud LLM rephrasing | *(empty → offline RAG)* |
| `OLLAMA_BASE_URL` / `OLLAMA_MODEL` | Optional local Ollama fallback | *(empty)* |
| `MAX_UPLOAD_MB` / `MAX_CSV_ROWS` / `MAX_CSV_COLS` | Incremental CSV streaming limits | `10` / `10000` / `40` |
| `RATE_LIMIT_PER_MINUTE` | In-memory per-IP sliding-window limit (`429`) | `180` |
| `SOLARSAATHI_DB_PATH` | SQLite persistence file path | `solarsaathi/solarsaathi_mvp.db` |
| `SOLARSAATHI_CORS_ORIGINS` | Allowed frontend origins | `http://localhost:5173,http://127.0.0.1:5173` |
| `VITE_API_BASE_URL` | Frontend build-time backend URL | `/api` |

## 3. Separate Production Deployment
- **Backend (FastAPI):** Deploy `solarsaathi/backend/`, `src/`, and `models/model_metrics.json` (mount private `statement_5/` & `models/best_model.joblib` securely — NEVER in public Git). Keep `SOLARSAATHI_ALLOW_GUEST_MODE=false`, configure `FIREBASE_PROJECT_ID` + `SOLARSAATHI_ADMIN_EMAILS`, and set `SOLARSAATHI_CORS_ORIGINS` to your deployed frontend domain:
  ```bash
  uvicorn solarsaathi.backend.main:app --host 0.0.0.0 --port 8000
  ```
- **Frontend (React + Vite):** Set `VITE_API_BASE_URL=https://your-api-domain.com/api` and `VITE_FIREBASE_*` keys at build time, run `npm install && npm run build` inside `solarsaathi/frontend/`, and serve `dist/`.

## 4. NDA & Privacy Reminder (Data Guide p. 16)
- Never commit `statement_5/`, `outputs/`, `artifacts/`, `models/*.joblib`, `*.db`, `backups/`, `.env`, or `.env.local`.
- Stage uploads strictly via `python scripts/build_github_upload.py` and verify with `python scripts/check_repo_safe.py`.
- Delete local hackathon dataset files and trained `.joblib` models by **31 Jan 2027**.
