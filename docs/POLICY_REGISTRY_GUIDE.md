# SolarSaathi 2.1 — Versioned Policy, Tariff & Subsidy Registry Guide

**Backend Module:** `solarsaathi/backend/policy_registry.py`  
**Database Tables:** `policy_registry`, `policy_audit_log` (SQLite)

---

## 1. Single Source of Truth Architecture
`Household Advisor` (`src/solar_advisor.py`), `Solar AI Copilot` (`copilot_engine.py`), `Solar Adoption Navigator` (`adoption.py`), `What-If Simulator`, and `Reports` (`services.py`) all pull active policy rules from `get_active_policy_map(as_of_date, consumer_category)`.

Selection rules:
- Only selects `status = 'published'`.
- Strictly **excludes expired records** (`effective_until < as_of_date`).
- Strictly **excludes future-dated records** (`effective_from > as_of_date`).
- Matches `consumer_category` (or `'All'`).
- Picks highest `version` (tie-break: latest `effective_from`).
- If a policy key is missing/expired: subsidy applies **`₹0`** (`status = "unavailable"`), and tariff falls back **only** when explicitly tagged **`illustrative_fallback`** with `policy_warnings` surfaced to the user.

## 2. Seeded Policy Records (`9` Versioned · `7` Currently Active Published)

| Policy Key | Ver | Title / Key Value | Effective Period | Status |
|---|---|---|---|---|
| `oerc_lt_domestic_slabs` | `v2` | **OERC FY 2026–27 LT Domestic** (`₹2.90 / ₹4.70 / ₹5.70 / ₹6.10` per kWh; MMFC `₹20/kW/mo`; prompt `₹0.10/kWh`, digital `4%`, e-bill `₹10`; duty excluded) — *Order passed 2026-03-24* | `2026-04-01` → `2027-03-31` | **`published`** *(active)* |
| `oerc_lt_domestic_slabs` | `v1` | OERC FY 2025–26 LT Domestic *(Historical)* | `2025-04-01` → `2026-03-31` | **`expired`** *(excluded)* |
| `pm_surya_ghar_cfa` | `v1` | **PM Surya Ghar CFA — General States (incl. Odisha):** `1 kW ₹30k · 2 kW ₹60k · 3–10 kW ₹78k` cap (`₹0` state top-up assumed; ALMM/DCR required) | `2024-02-13` → open | **`published`** *(active)* |
| `pm_surya_ghar_special_cfa` | `v1` | Special Category States/UTs Reference (`₹33k / ₹66k / ₹85.8k`, **NOT Odisha**) | `2024-02-13` → open | **`published`** *(ref only)* |
| `pm_surya_ghar_loan_info` | `v1` | Collateral-free concessional loan guidance (illustrative `~7%`, up to `10 yrs`, lender terms vary — never guaranteed) | `2024-02-13` → open | **`published`** *(active)* |
| `odisha_state_topup` | `v1` | Odisha state top-up *(pending direct official OREDA/DoE PDF; `₹0` applied)* | `2025-01-01` → open | **`under_review`** *(excluded)* |
| `cea_co2_factor` | `v22` | CEA CO₂ Baseline Database v22.0 (`0.675 kg CO₂/kWh`) | `2025-04-01` → open | **`published`** *(active)* |
| `odisha_net_metering` | `v1` | Odisha Net Metering (`₹0` conservative default excess credit) | `2024-01-01` → open | **`published`** *(active)* |
| `mnre_rooftop_area_rule` | `v1` | Shadow-free rooftop sizing rule (`~100 sq ft/kW`) | `2024-01-01` → open | **`published`** *(active)* |

*Note: Existing SQLite databases upgrade idempotently inside `seed_policies_if_empty()`, retiring the old `v1` FY 2025–26 tariff row to `expired` and inserting `v2` FY 2026–27 plus new keys without overwriting admin-created versions.*

## 3. Enforced Lifecycle State Machine
- New records created via `POST /api/admin/policies` **must start in `draft` or `under_review`** (direct `published` creation returns `400`).
- Allowed transitions (`ALLOWED_TRANSITIONS`):
  - `draft` → `under_review`, `archived`
  - `under_review` → `verified`, `draft`, `archived`
  - `verified` → `published`, `under_review`, `archived`
  - `published` → `expired`, `archived`
  - `expired` → `archived`
  - `archived` → *(terminal)*
- Validates `http(s)://` `source_url`, ISO `YYYY-MM-DD` dates (`effective_until >= effective_from`), structured `value` schema per known key, and mandatory approval note when transitioning to `verified` or `published`. Every action logs to `policy_audit_log`.
