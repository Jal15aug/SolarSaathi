# Stage 2 Submission Checklist — Team: The Blackouts

**Project:** SolarSaathi 2.1 (React + TypeScript + FastAPI + SQLite + Scikit-learn, plus Streamlit backup)  
**Deadline:** **22 December 2026, 23:59 IST** (Odisha Energy Innovation Hackathon 2027)  
**Portal:** Submit inside the **Stage 2 checkpoint** of your applicant portal.

---

## 1. Is a Running Server Required on GitHub?
**NO.** Do **not** try to upload a running server, `.env`, database, or trained model to GitHub. GitHub stores only **source code and documentation**. Reviewers run SolarSaathi 2.1 locally via `run_solarsaathi.bat` (or FastAPI + Vite dev server, with `app.py` / `run_app.bat` as the Streamlit backup).

---

## 2. What You MUST Submit in Stage 2 (Data Guide p. 12)

| # | Deliverable | Status | What to do |
|---|---|---|---|
| **1** | **Private GitHub repository link** *(code only — never data, secrets, DB, or models!)* | Ready in `github_upload/` (`98` verified safe files) | Upload **only the contents of `github_upload/`** to a **PRIVATE** GitHub repo. Run `scripts/check_repo_safe.py` beforehand. Never upload `statement_5/`, `outputs/`, `artifacts/`, `models/*.joblib`, `*.db`, `.env`, `.env.local`, or `backups/`. |
| **2** | **Presentation deck (10 to 14 slides)** | Ready (`docs/presentation.html`, **14 slides**) | Open `docs/presentation.html` in Chrome/Edge → press **`Ctrl+P`** → choose **Save as PDF** (Landscape, Background graphics **ON**, Margins **None**). Optionally paste live screenshots from `http://127.0.0.1:5173/`. |
| **3** | **Short technical note** | Ready (`docs/technical_note.md`) | Upload as Markdown or export to PDF. Supplemental architecture/audit docs live in `docs/`. |
| **4** | **3-minute demo video** | Script ready (`docs/demo_script_3min.md`) | Launch `run_solarsaathi.bat`, record **`http://127.0.0.1:5173/`** following the timed 2:55–3:00 walkthrough (Command Centre → ML Lab / Explainable ML → DISCOM → Advisor / Adoption Navigator → Copilot / Reports → Admin Policy Registry). |
| **5** | *If requested by committee:* **`<TeamID>_S5_predictions.csv`** | Exporter ready | Run `.venv\Scripts\python.exe scripts/export_submission.py --team-id YOUR_TEAM_ID`. Output already verified: **1,732 distinct keys**, **2 empty dates kept empty**. |

---

## 3. Exact Steps to Upload Safely to a Private GitHub Repo

1. Confirm safety scan passes:
   ```powershell
   .venv\Scripts\python.exe scripts\check_repo_safe.py
   ```
   Verified result: **`[PASS] Repository is clean: no datasets, no .joblib models, no SOL IDs, no API keys.`** (`98` safe files).
2. *(Whenever code changes)* Refresh `github_upload/`:
   ```powershell
   .venv\Scripts\python.exe scripts\build_github_upload.py
   ```
3. Create a **PRIVATE** repository on GitHub (e.g., `solarsaathi-odisha-the-blackouts`).
4. **Without Git (GitHub web upload):** open `github_upload/` and upload **only its contents** (never drag the whole workspace folder!).
5. **With Git** *(if installed)*: initialize inside `github_upload/` or push from root respecting `.gitignore` (`git status` must NOT list `.env`, `.env.local`, `statement_5/`, `artifacts/`, `outputs/`, `backups/`, `*.db`, or `*.joblib`).
6. **Firebase Console manual setup (for live optional sign-in):** In project `solarsaathi-dbd95`, enable **Google** and **Email/Password** sign-in and add `127.0.0.1` under **Authorized domains**; optionally set `SOLARSAATHI_ADMIN_EMAILS=<your-email>` in local `.env` and restart FastAPI to unlock Admin mutations/logs/Policy Registry transitions.
7. Share private repo access with PanIIT only when requested via the portal.
8. **Data deletion rule (Data Guide p. 16):** Delete local `statement_5/` data and trained `.joblib` models by **31 January 2027** at the latest.
