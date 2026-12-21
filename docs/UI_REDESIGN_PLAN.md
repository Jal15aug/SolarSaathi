# SolarSaathi 2.0 — UI Redesign Plan

## 1. Visual Language
- **Aesthetic:** Precision renewable-energy SaaS (calm, structured, data-dense without clutter).
- **Palette (Light Theme):** Canvas `#F5F7FA`, Surface `#FFFFFF`, Secondary `#EEF2F6`, Primary Navy `#102A43`, Deep Navy `#0B1F33`, Solar Amber `#F5A623`, Warm Yellow `#FFC857`, Solar Green `#16865B`, Teal `#148A8A`, Text `#172B4D` / `#52647A` / `#8190A5`, Border `#E3E9F0`.
- **Palette (Dark Theme):** Canvas `#0B1220`, Surface `#111C2E`, Secondary `#162338`, Border `#22314A`, Text `#F1F5F9` / `#94A3B8` / `#64748B`, keeping `#F5A623`, `#16865B`, and `#148A8A` legible.
- **Typography:** Inter (primary), Noto Sans Oriya (Odia fallback), JetBrains Mono (tabular numerals).
- **Spacing & Geometry:** 4px scale, `12px–16px` card radius, `1px` subtle borders, `8px–10px` buttons (`40–44px` height), Lucide icons only (`16/18/20/24px`).

## 2. Page Differentiation
| Page | Feel & Distinct Layout |
|---|---|
| Command Centre | Executive energy dashboard (Navy/Amber hero + 5 KPIs + 8/4 charts + evidence insights + readiness rail) |
| Household Advisor | Guided 5-step consultation wizard with roof diagrams, validation & structured recommendation report |
| ML Lab | Technical data science workspace (4 tabs: Dataset schema, Performance, Prediction Explorer, Monitoring) |
| Explainable ML | Transparency & model-audit studio (global vs local distinction, regime errors, lag disclosure) |
| DISCOM Intelligence | Operational utility analytics console (filter bar, circle schematic explorer, heatmap, anomaly queue) |
| Solar AI Copilot | 3-pane modern AI product (sessions list + structured tool-card chat + grounding context panel) |
| What-If Simulator | Interactive 2-column decision workbench (sliders + SQLite scenario CRUD + multi-chart comparison) |
| Knowledge Hub | Structured research library (category tiles, search/filters, detail drawer) |
| Reports | Publishing workspace (5 report categories, section config, preview, print-PDF/HTML/CSV/copy) |
| Admin & Health | Operations centre (readiness matrix, schema check, logs, token-gated controls) |

## 3. Anti-Patterns Eliminated
- No hardcoded/fabricated trend deltas, district GIS stats, or mock AI replies.
- No giant single-page form in Household Advisor.
- No decorative search box (`Ctrl+K` actually filters routes + queries `/api/knowledge`).
- No claiming global feature importance explains an individual record.
- No unauthenticated destructive admin buttons.
