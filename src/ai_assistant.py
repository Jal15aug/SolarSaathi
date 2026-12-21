"""Grounded AI Solar Guidance Assistant v2.

Strictly grounded in:
1. Live Household Advisor calculations (when present in session).
2. Real ML model metrics from models/model_metrics.json.
3. Verified PM Surya Ghar CFA, OERC FY 2026-27 4-slab energy charges, and CEA v22.0 CO2 factor.
Optional OPENAI_API_KEY env var; safe deterministic offline mode when unset.
Never stores keys in code. Never makes autonomous decisions or contacts consumers.
"""

from __future__ import annotations

import json
import os
from typing import Any

import requests


def has_llm_key() -> bool:
    return bool(os.getenv("GEMINI_API_KEY", "").strip() or os.getenv("OPENAI_API_KEY", "").strip())


def _build_grounding_context(
    advisor_result: dict[str, Any] | None,
    model_metrics: dict[str, Any] | None,
) -> str:
    parts: list[str] = [
        "Verified Central Subsidy (PM Surya Ghar: Muft Bijli Yojana, residential only):",
        "- 1 kW: Rs 30,000 | 2 kW: Rs 60,000 | 3-10 kW: Rs 78,000 CFA (capped at 3 kW)",
        "- No Odisha state top-up amount assumed; check OREDA / PM Surya Ghar portal.",
        "Verified OERC FY 2026-27 LT Domestic Slabs (energy charge only; excludes MMFC ₹20/kW/mo, duty & rebates):",
        "- 0-50 units: Rs 2.90 | 51-200: Rs 4.70 | 201-400: Rs 5.70 | 401+: Rs 6.10/kWh",
        "Verified Emission Factor: CEA CO2 Baseline v22.0 FY 2025-26 = 0.675 kg CO2/kWh.",
    ]

    if model_metrics:
        sel = model_metrics.get("selected_model", "Unknown")
        matched = next((m for m in model_metrics.get("models", []) if m["name"] == sel), None)
        if matched:
            cv = matched["cv_metrics"]
            va = matched["val_metrics"]
            floor = model_metrics.get("official_wape_floor", {}).get("wape_pct", 7.0)
            parts.append(
                f"Actual ML Model ({sel}): 5-fold GroupKFold CV WAPE={cv['wape_pct']:.2f}% "
                f"(MAE {cv['mae']:.2f} kWh) | Holdout val WAPE={va['wape_pct']:.2f}% "
                f"(MAE {va['mae']:.2f} kWh, R2={va['r2']:.3f}) | Official test floor ~{floor:.0f}%."
            )
            parts.append(
                f"Final test submission model refit on train+val: {model_metrics.get('retrained_on_full_labeled', False)}."
            )

    if advisor_result and advisor_result.get("ok"):
        inp = advisor_result["inputs"]
        out = advisor_result["outputs"]
        pb = f"{out['payback_years']} years" if out["payback_years"] is not None else "N/A"
        parts.append(
            "Current Household Advisor Estimate (user inputs & editable assumptions):\n"
            f"- Circle: {inp['location_circle']} | Category: {inp['consumer_category']} | Tariff: {inp['tariff_label']}\n"
            f"- Consumption: {inp['monthly_consumption_kwh']:.0f} kWh/mo | Proposed: {inp['capacity_kw']:.1f} kW (Rule-of-thumb: {out['recommended_capacity_kw']:.1f} kW)\n"
            f"- Est. gen: {out['est_monthly_gen_kwh']:.1f} kWh/mo ({out['est_yearly_gen_kwh']:.0f} kWh/yr)\n"
            f"- Energy bill: Rs {out['bill_before_inr']:,.0f} -> Rs {out['bill_after_inr']:,.0f}/mo\n"
            f"- Savings: Rs {out['est_monthly_savings_inr']:,.0f}/mo (Rs {out['est_yearly_savings_inr']:,.0f}/yr)\n"
            f"- Cost: Rs {out['gross_system_cost_inr']:,.0f} gross - Rs {out['central_subsidy_inr']:,.0f} CFA = Rs {out['net_system_cost_inr']:,.0f} net\n"
            f"- Simple payback: {pb} | 25-yr net profit: Rs {out['lifetime_net_profit_25y_inr']:,.0f}\n"
            f"- CO2 saved: {out['annual_co2_tonnes']:.2f} t/yr ({out['lifetime_co2_tonnes']:.1f} t over 25 yrs)\n"
            f"- Illustrative loan EMI ({inp['loan_interest_pct']:.1f}%, {inp['loan_tenure_years']} yrs): Rs {out['monthly_emi_inr']:,.0f}/mo"
        )

    return "\n".join(parts)


def _fallback_answer(
    question: str,
    advisor_result: dict[str, Any] | None,
    model_metrics: dict[str, Any] | None,
) -> str:
    q = question.lower().strip()
    has_adv = bool(advisor_result and advisor_result.get("ok"))

    if any(k in q for k in ["co2", "carbon", "environment", "emission", "tree", "green", "climate"]):
        if not has_adv:
            return (
                "Each kWh of rooftop solar avoids roughly **0.675 kg CO₂** per the verified "
                "**CEA CO₂ Baseline Database v22.0 (FY 2025–26 All-India weighted average)**. "
                "Open the **Household Solar Advisor** to see exact annual & 25-year impact for your system."
            )
        out = advisor_result["outputs"]
        inp = advisor_result["inputs"]
        return (
            "### Environmental Impact Estimate\n"
            f"Using the verified **CEA v22.0 (FY 2025–26)** grid emission factor (**0.675 kg CO₂/kWh**):\n"
            f"- **Annual CO₂ avoided** ({inp['capacity_kw']:.1f} kW): **{out['annual_co2_tonnes']:.2f} tonnes/year**\n"
            f"- **25-year CO₂ avoided** (with {inp['degradation_pct_per_year']:.1f}%/yr degradation): **{out['lifetime_co2_tonnes']:.1f} tonnes**\n"
            f"- **Illustrative tree equivalent**: ~**{out['equiv_trees_per_year']:.0f} mature trees/year** *(rule-of-thumb: ~21 kg CO₂/tree/yr)*"
        )

    if any(k in q for k in ["loan", "emi", "finance", "installment", "bank"]):
        if not has_adv:
            return (
                "Visit the **Household Solar Advisor** first so I can show the illustrative monthly EMI "
                "for your exact net system cost after PM Surya Ghar subsidy."
            )
        inp = advisor_result["inputs"]
        out = advisor_result["outputs"]
        return (
            "### Illustrative Solar Loan / EMI Estimate\n"
            f"- **Loan amount (net cost after CFA)**: **₹{out['net_system_cost_inr']:,.0f}**\n"
            f"- **Assumed terms (editable)**: **{inp['loan_interest_pct']:.1f}% p.a.** for **{inp['loan_tenure_years']} years**\n"
            f"- **Estimated monthly EMI**: **₹{out['monthly_emi_inr']:,.0f}/month**\n"
            f"- **Monthly savings vs EMI**: ₹{out['est_monthly_savings_inr']:,.0f} − ₹{out['monthly_emi_inr']:,.0f} = "
            f"**₹{out['net_monthly_during_loan_inr']:+,.0f}/month** during loan tenure.\n\n"
            "*Disclaimer: Interest rates & collateral-free loan eligibility depend on the lending bank—verify before applying.*"
        )

    if any(k in q for k in ["slab", "tariff", "oerc", "unit rate", "bill"]):
        lines = [
            "### Verified OERC LT Domestic Energy Charges (FY 2026–27)",
            "- **0–50 units**: ₹2.90 / kWh",
            "- **51–200 units**: ₹4.70 / kWh",
            "- **201–400 units**: ₹5.70 / kWh",
            "- **401+ units**: ₹6.10 / kWh",
            "*Energy charge only; excludes fixed charges, electricity duty, and timely-payment rebates.*",
        ]
        if has_adv:
            out = advisor_result["outputs"]
            lines.append(
                f"\nYour current estimate drops the monthly energy bill from **₹{out['bill_before_inr']:,.0f}** "
                f"to **₹{out['bill_after_inr']:,.0f}** (saving **₹{out['est_monthly_savings_inr']:,.0f}/mo**)."
            )
        return "\n".join(lines)

    if any(k in q for k in ["subsidy", "cfa", "surya ghar", "grant", "scheme", "eligibility", "oreda", "apply", "step"]):
        lines = [
            "### Verified PM Surya Ghar: Muft Bijli Yojana (Central CFA)",
            "- **1 kW residential**: ₹30,000",
            "- **2 kW residential**: ₹60,000",
            "- **3 kW to 10 kW residential**: **₹78,000** *(maximum cap at 3 kW)*",
            "- **Eligibility**: residential DISCOM connection (TPCODL/TPNODL/TPSODL/TPWODL), shadow-free roof, ALMM/DCR equipment, empanelled vendor.",
            "- **State top-up note**: No Odisha state top-up is assumed—verify active notifications on the national portal or OREDA.",
        ]
        if has_adv:
            out = advisor_result["outputs"]
            inp = advisor_result["inputs"]
            lines.append(
                f"\nFor your **{inp['capacity_kw']:.1f} kW** ({inp['consumer_category']}) input, "
                f"estimated central subsidy = **₹{out['central_subsidy_inr']:,.0f}** "
                f"(net cost **₹{out['net_system_cost_inr']:,.0f}**)."
            )
        return "\n".join(lines)

    if any(k in q for k in ["payback", "saving", "roi", "cost", "money", "profit", "25"]):
        if not has_adv:
            return (
                "Enter your **monthly consumption and capacity** on the **Household Solar Advisor** page first. "
                "I only explain savings and payback from your actual inputs—never invented figures."
            )
        inp = advisor_result["inputs"]
        out = advisor_result["outputs"]
        pb = f"**{out['payback_years']} years**" if out["payback_years"] is not None else "N/A"
        return (
            "### Savings, Payback & 25-Year Value *(Illustrative Estimate)*\n"
            f"- **Monthly savings**: **₹{out['est_monthly_savings_inr']:,.0f}/mo** (**₹{out['est_yearly_savings_inr']:,.0f}/yr**)\n"
            f"- **Energy bill**: ₹{out['bill_before_inr']:,.0f} → **₹{out['bill_after_inr']:,.0f}/mo**\n"
            f"- **Net cost after CFA**: **₹{out['net_system_cost_inr']:,.0f}** (gross ₹{out['gross_system_cost_inr']:,.0f} − CFA ₹{out['central_subsidy_inr']:,.0f})\n"
            f"- **Simple payback**: {pb}\n"
            f"- **25-year cumulative net savings**: **₹{out['lifetime_net_profit_25y_inr']:,.0f}** "
            f"*({inp['degradation_pct_per_year']:.1f}%/yr degradation, {inp['tariff_escalation_pct_per_year']:.1f}%/yr escalation)*"
        )

    if any(k in q for k in ["size", "sizing", "kw", "capacity", "sweet spot", "recommend"]):
        if not has_adv:
            return (
                "Go to the **Household Solar Advisor** to compare **1 kW through 5 kW side-by-side** "
                "and see the rule-of-thumb size (`monthly usage ÷ specific yield`)."
            )
        inp = advisor_result["inputs"]
        out = advisor_result["outputs"]
        return (
            "### Solar Sizing Guidance *(Rule-of-Thumb Estimate)*\n"
            f"- Monthly usage: **{inp['monthly_consumption_kwh']:.0f} kWh/mo** · Yield assumption: **{inp['specific_yield_kwh_per_kw_month']:.0f} kWh/kWp/mo**\n"
            f"- Rule-of-thumb recommendation: **~{out['recommended_capacity_kw']:.1f} kW** (selected: **{inp['capacity_kw']:.1f} kW**, offsetting ~**{out['bill_coverage_pct']:.0f}%**)\n"
            "- **Subsidy sweet spot**: Central CFA increases ₹30k/kW up to 2 kW and +₹18k for the 3rd kW (**₹78,000 cap at 3 kW**). Check the **Compare 1–5 kW** tab in the Advisor!"
        )

    if any(k in q for k in ["model", "predict", "ml", "wape", "mae", "accuracy", "ensemble", "generation", "anomaly"]):
        if not model_metrics:
            return "Model metrics file not found. Run `scripts/train_model_v2.py` first."
        sel = model_metrics.get("selected_model", "Unknown")
        matched = next((m for m in model_metrics.get("models", []) if m["name"] == sel), None)
        if not matched:
            return f"Selected model: `{sel}`."
        cv = matched["cv_metrics"]
        va = matched["val_metrics"]
        floor = model_metrics.get("official_wape_floor", {}).get("wape_pct", 7.0)
        v1 = model_metrics.get("v1_comparison", {})
        delta_line = ""
        if v1:
            delta_line = (
                f"- **v1 → v2 improvement**: Val WAPE **{v1.get('v1_val_wape_pct', 0):.2f}% → {va['wape_pct']:.2f}%**, "
                f"CV WAPE **{v1.get('v1_cv_wape_pct', 0):.2f}% → {cv['wape_pct']:.2f}%**\n"
            )
        return (
            f"### ML Generation Model (`{sel}`)\n"
            f"- **5-fold consumer-grouped CV (`train/`)**: WAPE **{cv['wape_pct']:.2f}%**, MAE **{cv['mae']:.2f} kWh**\n"
            f"- **Holdout validation (`val/`)**: WAPE **{va['wape_pct']:.2f}%**, MAE **{va['mae']:.2f} kWh**, R² **{va['r2']:.3f}**\n"
            f"{delta_line}"
            f"- **Official irreducible floor (Data Guide p. 14)**: ~**{floor:.0f}% WAPE** (repeated keys with differing hidden values)\n"
            f"- **Features**: `{model_metrics.get('feature_count', 100)}` leakage-free features (meter readings, `MRU` types, billing intervals, lags, pre-solar baselines). Withheld target columns are strictly excluded."
        )

    return (
        "I'm a **read-only, grounded guidance assistant**. Ask me about:\n"
        "- **ML model accuracy**, v1→v2 improvements, and WAPE vs the ~7% floor\n"
        "- **Savings, payback & 25-year value** (from your Advisor inputs)\n"
        "- **OERC 4-slab domestic tariff** (`₹2.90–₹6.10/kWh`)\n"
        "- **PM Surya Ghar central subsidy** slabs & eligibility\n"
        "- **Solar system sizing**, **EMI loan estimate**, or **CO₂ avoided**"
    )


def answer_question(
    question: str,
    advisor_result: dict[str, Any] | None = None,
    model_metrics: dict[str, Any] | None = None,
) -> tuple[str, str]:
    api_key = os.getenv("OPENAI_API_KEY", "").strip()
    if not api_key:
        return (
            _fallback_answer(question, advisor_result, model_metrics),
            "Safe Grounded Mode (offline · rule-grounded)",
        )

    context = _build_grounding_context(advisor_result, model_metrics)
    model_name = os.getenv("OPENAI_MODEL", "gpt-4o-mini").strip() or "gpt-4o-mini"
    system_prompt = (
        "You are a concise guidance assistant for the Odisha Rooftop Solar Adoption Platform. "
        "STRICT RULES: Quote ONLY numbers and rules from CONTEXT. Never invent tariffs, state top-ups, "
        "or predictions. Distinguish ML outputs from illustrative estimates. Advisory only.\n\n"
        f"CONTEXT:\n{context}"
    )
    try:
        resp = requests.post(
            "https://api.openai.com/v1/chat/completions",
            headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
            data=json.dumps({
                "model": model_name,
                "temperature": 0.2,
                "max_tokens": 500,
                "messages": [
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": question},
                ],
            }),
            timeout=25,
        )
        resp.raise_for_status()
        return resp.json()["choices"][0]["message"]["content"].strip(), f"LLM Mode ({model_name}, grounded)"
    except Exception as exc:
        return (
            f"{_fallback_answer(question, advisor_result, model_metrics)}\n\n"
            f"*(Fell back safely — API error: `{type(exc).__name__}`)*",
            "Safe Grounded Fallback Mode",
        )
