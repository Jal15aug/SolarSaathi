# Stage 2 Presentation Deck Outline (14 Slides)

**Team:** The Blackouts · Adani University  
**Project:** SolarSaathi 2.1 — Intelligent Rooftop Solar Adoption Acceleration Platform  
**Problem 5:** Rooftop Solar Adoption Acceleration Platform  
**Format:** 10–14 slides required (Data Guide p. 12) · Target deadline: **22 Dec 2026, 23:59 IST**

*(All numbers come directly from `models/model_metrics.json`, `artifacts/stage1_inspection.json`, and executed test runs. Raw `SOL...` IDs stay out of slides.)*

---

### Slide 1 — Title Slide
- **Title:** SolarSaathi 2.1 — Rooftop Solar Adoption Acceleration Platform
- **Subtitle:** Problem 5 · Odisha Energy Innovation Hackathon 2027 (Stage 2 Build)
- **Team:** The Blackouts (Adani University) — Dhruvil Vipul Patel, Jal Alpesh Patel, Vraj DineshChandra Patel, Mudra Mehul Patel, Hetvi Alpesh Patel
- **One-liner:** Trustworthy ML generation forecasting, OERC 4-slab household advisor, 6-stage adoption navigator, anonymised DISCOM intelligence, audited policy registry, and a tool-grounded AI copilot.

### Slide 2 — Problem & Why Static Calculators Fail
- Flat online calculators overpromise savings in Odisha; DISCOM planners lack trustworthy analytics turned into action.
- **Measured proof on `val/`:** A static `100 kWh/kWp/mo` rule scores **79.81% WAPE** post-meter (**210.58%** unconditional!).
- OERC FY 2025–26 LT domestic tariffs run in 4 progressive slabs (`₹2.90 → ₹4.70 → ₹5.70 → ₹6.10/kWh`).

### Slide 3 — Official Dataset Audit (`rooftop_solar_monthly`)
- `11,869` billing rows · `1,100` solar consumers · Oct 2025 – Sep 2026 · 5 circles (`train`: 770, `val`: 166, `test`: 164 consumers, **zero overlap**).
- Key findings: **70.2% zero-gen rows** (mid-2026 rollout jump: `3` active bills in May → `750` in June 2026), **`sol_inst_pack = 0`** on 34–40% of rows (unit unconfirmed), **`1,732` distinct test keys** from `1,761` rows, **2 empty dates preserved**, existing solar consumers only.

### Slide 4 — SolarSaathi 2.1 Architecture (11 Modules)
- End-to-end flow: `Parquet Data (local)` → `100 Leak-Free Features` → `v3 OOF Ensemble (936 consumers refit)` → `FastAPI + SQLite + Policy Registry + Firebase Auth` → `React + TypeScript (11 Routes, Light/Dark, EN/HI/OR)` + `Streamlit Backup`.
- Clear separation: **ML Output** (metered generation) vs **Illustrative Estimates** (prospective sizing) vs **Official Verified Rules** (versioned policy registry).

### Slide 5 — Leakage-Free Feature Engineering
- Forbidden target/derived columns blocked via automated assertion (`tot_sol_gen_units_kwh`, `tot_sol_gen_units_kvh`, `gross_cons_units`).
- 5 groups (100 features): energy & physics interactions, `MRU`/route markers (`LTSOL`), billing-interval & meter lifecycle dates, load ratios, and consumer pre-solar/lag history.
- Physics breakthrough: `self_cons = gen − exp` is ≥ 0 on **99.51%** of active bills.

### Slide 6 — ML Experiments & Baseline Comparison
- Full verified table from `models/model_metrics.json`:
  - Train Mean: `144.17% CV` / `144.13% Val`
  - Static `100/kWp` (post-meter): `79.81% Val` (`210.58%` raw)
  - Export Only: `43.74% CV` / `44.33% Val`
  - Random Forest v1 (51 feat): `13.12% CV` / `18.59% Val` (MAE `8.80 / 12.19`, `R² 0.845`)
  - Extra Trees v3: `12.51% CV` / `18.16% Val` (`R² 0.844`)
  - Bagged 2S-Res HGB (5-seed, v3): `11.82% CV` / **`16.62% Val`** (MAE **`10.89`**, `R² 0.858`)
  - **Optimal OOF Ensemble v3 ★**: **`11.62% CV`** / `16.91% Val` (MAE `7.80 / 11.08`, **`R² 0.858`**)
- Split-conformal P10–P90 active coverage: **80.3%**. `Sep '26` time holdout: **23.67% WAPE** (`858` active rows).

### Slide 7 — Error Analysis & Explainable ML (`#/explainable`)
- Regime breakdown (`val/`, 1,800 rows) + top-3/top-5 anomaly impact (`16.91%` → **`11.96%` clean-160 slice**, MAE `7.73 kWh`).
- Official **~7.0% duplicate-key WAPE floor** (Data Guide p. 14).
- **Explainable ML module** explicitly distinguishes global importance, ensemble weights (`50.4%` 2S-Res GBR, `32.2%` Bagged HGB, `15.1%` ET, `2.4%` 2S-RF Log), and non-causal batch lags—never claiming per-record SHAP or causation.

### Slide 8 — Household Solar Advisor (`#/advisor`)
- 5-step guided wizard (`Details → Usage → Rooftop → Preferences → Recommendation`).
- Deep navy Recommendation Hero, before/after bill comparison, 3-option table, peer benchmark, and expandable `Why are we recommending this system?`.
- Verified rules (`300 kWh/mo`, `3 kW`, `₹60k/kW` assumed): `360 kWh/mo` (`4,320 kWh/yr`), energy bill `₹1,420 → ₹0` (excl. fixed charges/duty), net cost `₹1,02,000` after **`₹78,000` PM Surya Ghar CFA**, payback `~5.99 yrs`.

### Slide 9 — Solar Adoption Navigator & Policy Registry (`#/navigator`, `#/admin`)
- **6 interactive stages**: Household Readiness → Scheme & Application → DISCOM & Vendor → Installation Prep → Inspection & Commissioning → Subsidy & Post-Installation.
- Checklist-derived **Readiness Completion %** (explicitly non-ML), stage notes, save/reset, `Readiness Report` download, verified official portals only (`mnre.gov.in`, `pmsuryaghar.gov.in`, `oredaodisha.com`, `orierc.org`, `myscheme.gov.in`).
- **Versioned Policy Registry**: 5 verified published seeds (`pm_surya_ghar_cfa`, `oerc_lt_domestic_slabs`, `cea_co2_factor`, `odisha_net_metering`, `mnre_rooftop_area_rule`), full lifecycle & audit log.

### Slide 10 — DISCOM Intelligence (`#/discom`)
- Anonymised analytics across `train/` + `val/` (`936` consumers, `Consumer-XXXX`).
- Mid-2026 surge (`3` May → `750` June active bills, `188.6 MWh` generated in June).
- Interactive 5-circle Odisha Schematic Explorer (honest missing-GeoJSON notice), repeated `circles=` query params (handles commas in `"Electrical Circle,Cuttack"`), anomaly queue, and data quality.

### Slide 11 — Tool-Grounded Solar AI Copilot (`#/copilot`)
- 3-pane chat UI: session search/new/rename/delete, persisted 👍/👎 feedback, inline structured Sizing/Savings/ML cards, citations.
- **11 allowlisted deterministic backend tools** + TF-IDF RAG + prompt-injection filter.
- Safe offline mode by default (`OPENAI_API_KEY` and local `OLLAMA_BASE_URL` optional). Read-only guidance—never submits applications or contacts consumers automatically.

### Slide 12 — Security, Multi-User Auth & Accessibility
- **Firebase JWT verifier** (Google public certs, no service-account JSON) + optional Sign-In (`Google` / `Email+Password` / reset).
- **Multi-user SQLite isolation** (`owner_uid` migrations + indexes across user-owned tables).
- **Hardening:** RBAC fail-closed (`401`/`403`) on admin mutations/logs/policies/knowledge reviews, redacted non-admin logs, rate limiter (`429`), CSV upload cap (`413`), `25s` timeout.
- **UX:** EN / हिन्दी / ଓଡ଼ିଆ i18n, Light/Dark themes, `Ctrl+K` Command Palette, 6 Report categories (`HTML`/`CSV`/Print), responsive `390–1440px`.

### Slide 13 — Testing, Quality & Data Guide Compliance
- `pytest solarsaathi/tests/test_api.py -v`: **`13 passed, 1 warning`** (two-user isolation, policy lifecycle/audit, RBAC, Cuttack comma regression, minimal 4-col CSV).
- `npx tsc --noEmit && npm run build`: **`0` errors** (`2,026` modules).
- Live browser QA across redesigned routes, light/dark, mobile, and Journeys A–F: **`0` console errors, `0` failed HTTP requests**.
- `scripts/check_repo_safe.py`: **`[PASS]` (`98` safe files)**; `github_upload/` staged separately; `.env`, `.env.local`, `statement_5/`, `*.joblib`, `*.db`, `backups/` excluded. Submission export verified (`1,732` distinct keys, `2` empty dates).

### Slide 14 — Limitations, Pilot Roadmap & Close
- Data gaps: non-solar billing data needed for real adopter propensity; confirm `sol_inst_pack` unit; district GeoJSON & weather/irradiance needed.
- Tech limits: single-instance local SQLite; global importance (no per-record SHAP or PSI/KS drift yet); offline TF-IDF AI unless LLM configured.
- Pilot plan: single Odisha DISCOM circle human-in-the-loop pilot, quarterly retraining, automated anomaly review.
- Stage 1 concept projections kept strictly labelled as *illustrative*.
