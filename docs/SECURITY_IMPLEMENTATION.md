# SolarSaathi 2.1 — Security & Multi-User Data Isolation Implementation

**Modules:** `solarsaathi/backend/config.py`, `solarsaathi/backend/firebase_auth.py`, `solarsaathi/backend/db.py`, `solarsaathi/backend/main.py`, `solarsaathi/frontend/src/lib/api.ts`, `solarsaathi/frontend/src/context/AuthContext.tsx`

---

## 1. Authentication & Guest-Mode Enforcement
- **Explicit Guest Mode Gate (`SOLARSAATHI_ALLOW_GUEST_MODE`):**
  - Default in `config.py` and `.env.example`: **`false`** (production fail-closed).
  - Local dev/demo `.env` sets `SOLARSAATHI_ALLOW_GUEST_MODE=true` solely for local demonstration (never committed).
  - When `false`, **all personal-data endpoints** (`/api/assessments*`, `/api/adoption/journey*`, `/api/copilot/chat`, `/api/copilot/sessions*`, `/api/copilot/history`, `/api/copilot/feedback`, `/api/simulator/scenarios*`, `/api/reports*`, `/api/knowledge/submit`) enforce `Depends(require_personal_access)` and return **HTTP `401`** if unauthenticated.
  - Safe public aggregate/calculator endpoints (`/api/health`, `/api/ready`, `/api/overview`, `/api/policies*`, `/api/advisor/calculate`, `/api/advisor/peer-benchmark`, `/api/ml/*` read-only, `/api/discom/*` anonymised aggregate, `/api/knowledge`, `/api/simulator/compare`, `/api/simulator/sensitivity`) remain accessible without login.
- **Firebase ID Token Verification:** Pure-Python verification via `google.oauth2.id_token.verify_firebase_token` against Google public x509 certificates (`FIREBASE_PROJECT_ID=solarsaathi-dbd95` in local `.env`). Zero service-account JSON required. Frontend `api.ts` auto-attaches `Authorization: Bearer <idToken>` on every request, CSV upload, and blob download (including Advisor Step 5 report download!). Never trusts frontend-supplied `user_id`.

## 2. Role-Based Access Control (RBAC)
Roles resolved strictly server-side from verified email claims (`email_verified=True`):
- `admin` — email in `SOLARSAATHI_ADMIN_EMAILS`, or valid `X-Admin-Token` matching `SOLARSAATHI_ADMIN_TOKEN`.
- `analyst` — email in `SOLARSAATHI_ANALYST_EMAILS`.
- `household` — any other verified Firebase user.
- `guest` — ONLY when `SOLARSAATHI_ALLOW_GUEST_MODE=true`.
- `anonymous` — unauthenticated caller when guest mode is disabled (`401` on personal endpoints).

Protected admin endpoints enforcing `Depends(require_admin)` (`401` on invalid JWT, `403` on non-admin):
- `GET /api/admin/logs`
- `POST /api/admin/reload-caches`
- `GET /api/admin/policies`, `POST /api/admin/policies`, `POST /api/admin/policies/{id}/transition`
- `POST /api/admin/knowledge/{sub_id}/review`

`GET /api/admin/status` redacts `recent_requests`, `recent_errors`, and `knowledge_submissions` (`logs_redacted: true`) unless the caller is a verified Admin.

## 3. Multi-User Data Isolation (SQLite)
Idempotent `owner_uid` columns and indexes isolate `copilot_messages`, `copilot_sessions_meta`, `copilot_feedback`, `saved_scenarios`, `household_assessments`, `saved_reports`, and `adoption_journeys`. Verified via `test_policy_registry_adoption_navigator_and_two_user_isolation` (`User A` vs `User B`) and `test_guest_mode_disabled_blocks_personal_endpoints` in `solarsaathi/tests/test_api.py`.

## 4. Upload, Rate-Limit & AI Safety Hardening
- **Incremental CSV Upload Guard (`/api/ml/predict-csv`):** Reads in `64 KB` chunks and aborts immediately with HTTP **`413`** if bytes exceed `MAX_UPLOAD_MB` (`10 MB` default); validates UTF-8 text, non-empty content, header count (`MAX_CSV_COLS=40`), row count (`MAX_CSV_ROWS=10000`), required columns, numeric energy fields, and duplicate-key handling (`deduplicate=true`). Verified across **8 automated safety test cases**.
- **Rate Limiting:** Sliding-window per-IP limiter (`RATE_LIMIT_PER_MINUTE=180` default → HTTP `429`).
- **SQL Parameterisation:** Strictly `?` placeholders throughout `db.py` and `policy_registry.py`.
- **AI Safety:** Non-autonomous rule-based intent routing + allowlisted deterministic tools + prompt-injection sanitization before optional cloud/Ollama LLM calls; zero arbitrary SQL/Python/shell execution.
- **NDA & Secret Hygiene:** `.env`, `solarsaathi/frontend/.env.local`, `statement_5/`, `outputs/`, `artifacts/`, `models/*.joblib`, `*.db`, and `backups/` are gitignored and verified excluded by `scripts/check_repo_safe.py`.
