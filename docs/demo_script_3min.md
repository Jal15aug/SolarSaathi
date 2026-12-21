# 3-Minute Live Demo Script — Team: The Blackouts

**Project:** SolarSaathi 2.1 — Intelligent Rooftop Solar Adoption Acceleration Platform  
**Problem Statement:** Problem 5 · Odisha Energy Innovation Hackathon 2027  
**Total target length:** 2:55 – 3:00

## Preparation Before Recording / Presenting
1. Double-click `run_solarsaathi.bat` (starts FastAPI on `http://127.0.0.1:8000` and React web app on `http://127.0.0.1:5173`).  
   *(Backup Streamlit app: `run_app.bat` on `http://localhost:8501`.)*
2. Open `http://127.0.0.1:5173/` at 100% zoom, Light mode, full-screen (`F11`).
3. Confirm header badge reads **`Ready (Offline AI)`** (or configured LLM mode) and browser console is clean.
4. Close personal tabs and keep terminals hidden. Optional: press `Ctrl+K` once during rehearsal to test instant command search.

---

### [0:00 – 0:28] Command Centre (`#/command`) — Problem & Headline Results
- **Action:** Land on **Command Centre**. Briefly point to the navy/amber hero, the 5 live KPI cards, the Monthly Generation Trend chart, and the System Readiness panel.
- **Say:**
  > "Hello jury! We are **The Blackouts** from Adani University, presenting **SolarSaathi 2.1** for **Problem 5: Rooftop Solar Adoption Acceleration Platform**. In Odisha, flat calculators overpromise savings while DISCOM planners lack trustworthy analytics. Across **11,869 billing records from 1,100 solar consumers**, our **v3 leakage-free ensemble** achieves **11.62% cross-validation WAPE (7.80 kWh MAE)** and **16.91% holdout validation WAPE** (**11.96%** on the clean 160/166 consumer slice), preserving all **1,732 distinct test keys** and **2 empty dates** required by the Data Guide."

### [0:28 – 1:05] ML Lab & Explainable ML (`#/ml` → `#/explainable`) — Honest Benchmarks
- **Action:** Click **ML Lab** → show **Model Performance** leaderboard and Actual vs Predicted scatter → click **Model Monitoring** (`Sep '26` holdout + P10–P90 conformal replay) → click **Explainable ML** (ensemble weights donut + global importance disclosure).
- **Say:**
  > "We benchmark against **three real baselines**: Train Mean (**144.17% CV**), static **100 kWh/kWp/month** (**79.81% Val WAPE** post-meter, **210.58%** raw), and Export-Only (**44.33% Val**). Modeling **self-consumption = generation minus export** in a **5-seed Bagged Two-Stage Residual HGB** achieved **16.62% Val WAPE (10.89 kWh MAE, R² 0.858)**, and our OOF-tuned **v3 ensemble** hits **11.62% CV WAPE**—above the **~7% official duplicate-key floor**. We honestly disclose our **Sep 2026 time holdout (23.67% WAPE)**, show **80.3% active P10–P90 conformal coverage**, and in Explainable ML we explicitly separate global importance from causal or SHAP claims."

### [1:05 – 1:35] DISCOM Intelligence (`#/discom`) — Anonymised Utility Analytics
- **Action:** Click **DISCOM Intelligence**. Hover over the mid-2026 rollout curve, click a utility circle in the **Odisha Schematic Explorer**, and briefly scroll to the anonymised anomaly queue (`Consumer-XXXX`).
- **Say:**
  > "For DISCOM planners, every view is **strictly anonymised**—zero raw consumer IDs and zero fabricated district GIS maps. Across **5 Odisha utility circles**, active solar bills jump from **3 in May 2026 to 750 in June 2026**. Our schematic explorer filters safely across circles—including comma-containing names like `Electrical Circle,Cuttack`—and our anomaly queue flags unusual meter records for human inspection while transparently stating this dataset covers *existing* solar consumers only."

### [1:35 – 2:10] Household Advisor (`#/advisor`) → Solar Adoption Navigator (`#/navigator`)
- **Action:** Click **Household Advisor**, step through to **Step 5: Recommendation** (`300 kWh/mo`, OERC 4-slab domestic, `3 kW`), show the deep navy Recommendation Hero, before/after bill bar, 3-option comparison, and expandable **"Why are we recommending this system?"** Then click **"Start My Solar Journey"** to jump straight to **Solar Adoption Navigator**.
- **Say:**
  > "For households, prospective estimates are clearly separated from ML outputs. Using our **Versioned Policy Registry**—verified **OERC FY 2025–26 4-slab charges** (`₹2.90–₹6.10/kWh`) and **PM Surya Ghar CFA** capped at **₹78,000 for 3 kW**—a 300 kWh/month home sees transparent sizing, payback, and assumptions with zero unverified state top-ups. Clicking **Start My Solar Journey** opens our **6-stage Solar Adoption Navigator**, tracking verified official portal links (`mnre.gov.in`, `pmsuryaghar.gov.in`, `oredaodisha.com`, `orierc.org`) and a checklist-derived **Readiness Completion %**—never pretending to auto-submit applications."

### [2:10 – 2:40] Solar AI Copilot (`#/copilot`) & Reports (`#/reports`)
- **Action:** Click **Solar AI Copilot**, click a quick prompt (e.g., 6-stage journey or PM Surya Ghar eligibility) to show structured card + citations. Briefly click **Reports** (show 6 report categories including `Adoption Readiness`) and toggle **EN / ଓଡ଼ିଆ** or **Light / Dark**.
- **Say:**
  > "Our **read-only Solar AI Copilot** routes queries through **11 allowlisted deterministic backend tools** plus TF-IDF RAG citations and prompt-injection filtering—running safely offline with zero API keys required, or with optional OpenAI/Ollama models. Users can export **6 real report types**, switch between **English, हिन्दी, and ଓଡ଼ିଆ**, and use **Light/Dark mode**."

### [2:40 – 3:00] Security, Policy Registry & Close (`#/admin`)
- **Action:** Click **Admin & System Health**, briefly flash **Policy Registry** (`5` verified published policies) and **Logs (Admin Only)** redaction guard.
- **Say:**
  > "Behind the scenes, SolarSaathi 2.1 enforces **Firebase JWT verification**, **multi-user SQLite isolation**, **RBAC fail-closed admin APIs**, **rate limiting**, and an audited **Policy Registry**—verified with **13/13 passing pytest tests**, **zero TypeScript/build errors**, and **98 NDA-safe code files**. Thank you—we're **The Blackouts**, ready for your questions!"
