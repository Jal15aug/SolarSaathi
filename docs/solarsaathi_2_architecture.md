# SolarSaathi 2.0 → 2.1 — Architecture, Design System & Implementation Plan

> **Audit Note (Dec 2026):** This document captures the original SolarSaathi 2.0 design baseline (v2 ML model: 11.74% CV / 16.91% Val). Current production runs **SolarSaathi 2.1** with the **v3 Optimal OOF Ensemble** (`11.62%` CV / `16.91%` Val, `80.3%` active Split-Conformal P10–P90 coverage, `23.67%` Sep 2026 temporal holdout). See `TECHNICAL_AUDIT.md` and `FIXES_COMPLETED.md` for current status.

**Team:** The Blackouts (Adani University)  
**Hackathon:** Odisha Energy Innovation Hackathon 2027 · Problem Statement 5  
**Deadline:** 22 Dec 2026, 23:59 IST

---

## 1. Existing Verified Assets (Reused Directly — Zero Rework)

| Asset | Status | Details |
|---|---|---|
| Dataset (`statement_5/`) | Verified | 11,869 bills, 1,100 consumers, zero overlap across train/val/test, 1,732 distinct test keys, 2 empty dates preserved |
| ML Pipeline (`src/features.py`, `src/predict.py`) | Verified | 100 leakage-free features; forbidden target columns blocked by assertion |
| Model v2 (`models/best_model.joblib`, `models/model_metrics.json`) | Verified | **Optimal OOF Ensemble v2**: **11.74% CV WAPE (7.88 kWh MAE)** · **16.91% Val WAPE (11.08 kWh MAE, R² 0.856)**; **2S-Residual HGB SelfCons**: **16.75% Val WAPE**; refit on all 936 labeled consumers |
| Verified Domain Engines (`src/solar_advisor.py`, `src/ai_assistant.py`) | Verified | OERC FY 2025–26 4-slab charges (`₹2.90–₹6.10/kWh`), PM Surya Ghar CFA (`₹30k/₹60k/₹78k cap`), CEA CO₂ Baseline v22.0 (`0.675 kg CO₂/kWh`), grounded offline-safe AI copilot |
| Backup Streamlit App (`app.py`) | Verified | Kept untouched as fallback while SolarSaathi 2.0 launches alongside it |

---

## 2. Target Architecture (React + TypeScript + Tailwind + FastAPI + SQLite)

```text
solarsaathi/
  backend/
    config.py                 # Env settings, paths, verified constants
    db.py                     # SQLite MVP persistence (audit logs, saved reports, errors, copilot history)
    schemas.py                # Strict Pydantic v2 contracts
    knowledge_base.py         # Curated, source-linked Solar Knowledge Hub (verified dates)
    services.py               # Adapters over verified ML, Advisor, DISCOM, Report, and AI modules
    main.py                   # FastAPI app, CORS, exception logging, /api/health
    routers/
      overview.py             # GET  /api/overview
      advisor.py              # POST /api/advisor/calculate, /api/advisor/report
      ml.py                   # GET  /api/ml/metrics, /api/ml/validation, POST /api/ml/predict, /api/ml/predict-csv
      discom.py               # GET  /api/discom/summary, /api/discom/anomalies, /api/discom/export
      copilot.py              # POST /api/copilot/chat, GET /api/copilot/history
      knowledge.py            # GET  /api/knowledge?q=...
      simulator.py            # POST /api/simulator/compare
      reports.py              # GET  /api/reports, POST /api/reports/generate, GET /api/reports/{id}/download
      admin.py                # GET  /api/admin/status, GET /api/admin/logs
  tests/
    test_api.py               # Pytest integration tests for every endpoint & validation edge case
  frontend/
    index.html
    package.json
    vite.config.ts            # Dev proxy /api -> http://127.0.0.1:8000
    tailwind.config.js        # Design tokens (white, deep navy, emerald accent)
    src/
      index.css               # Typography, subtle dot canvas, scrollbar & print rules
      lib/
        api.ts                # Typed REST client with error normalization
        types.ts              # Shared TypeScript interfaces matching Pydantic schemas
        format.ts             # INR, kWh, MWh, percentage formatting helpers
      components/
        AppShell.tsx          # Collapsible responsive sidebar + top status bar
        ui.tsx                # Card, StatCard, Badge, PageHeader, EmptyState, LoadingState, ErrorBanner, ExplainabilityBox
      pages/
        ExecutiveCommandCentre.tsx
        HouseholdAdvisor.tsx
        PredictionLab.tsx
        DiscomIntelligence.tsx
        SolarAICopilot.tsx
        KnowledgeHub.tsx
        WhatIfSimulator.tsx
        ReportGenerator.tsx
        AdminMonitoring.tsx
```

---

## 3. Design System Tokens

- **Foundation:** Pure white (`#FFFFFF`) cards on subtle cool canvas (`#F6F8FB`)
- **Primary Dark:** Deep Navy (`#0B162C` sidebar / headers, `#132347` interactive accents)
- **Primary Energy Accent:** Emerald Green (`#059669` primary, `#10B981` active highlights, `#ECFDF5` soft tints)
- **Semantic Badges:** Actual Data (`Navy`), ML Prediction (`Emerald`), Engineering Estimate (`Amber #B45309`), AI Explanation (`Slate-Indigo #4338CA`)
- **Typography:** `Inter` / `Plus Jakarta Sans` UI + `JetBrains Mono` metrics/tables (`tabular-nums`)
- **Layout:** 256px dark-navy sidebar (mobile slide-over drawer), 60px crisp topbar with live backend health badge, 12-column responsive grid, restrained 150ms hover transitions

---

## 4. Milestone Plan (Incremental & Tested)

- **Milestone 1 — Architecture & Environment:** Audit assets, write blueprint, install FastAPI/Pydantic/Pytest/HTTPX & Node.js LTS.
- **Milestone 2 — FastAPI Backend & SQLite:** Build all 9 routers + AI Explanation Layer + `pytest` integration tests (verify 100% pass).
- **Milestone 3 — Frontend Design System & Shell:** Scaffold Vite + React + TypeScript + Tailwind + Recharts + Lucide; build `AppShell`, `ui.tsx`, typed API client.
- **Milestone 4 — Core Product Pages:** Executive Command Centre, Smart Household Advisor (with rooftop area!), AI Prediction Laboratory (live single + CSV batch + WAPE floor + explanations).
- **Milestone 5 — Intelligence & Guidance Pages:** DISCOM Intelligence (anonymised + anomalies + CSV export), Solar AI Copilot (grounded + history), Searchable Knowledge Hub (verified sources & dates).
- **Milestone 6 — Advanced Tools:** What-If Simulator (multi-scenario comparison), Report Generator (household, ML, DISCOM HTML/JSON), Admin & Monitoring (live health, model/data/API status, SQLite error logs).
- **Milestone 7 — QA, Security & Live Demo:** `npm run build`, `pytest`, live API + frontend smoke checks, `check_repo_safe.py` audit, updated `.gitignore` (excludes SQLite DB & `node_modules/`), launch live for preview!
