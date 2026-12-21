"""Household Solar Advisor v2.1 — policy-registry driven rules + transparent bill breakdown.

Single-source-of-truth design:
- Reads effective, published policy records via `policy_context` (from Policy Registry).
- Never silently applies an expired or future policy as verified:
  - Missing subsidy policy -> ₹0 applied, status = "unavailable" / verification_required.
  - Missing tariff policy -> marked "illustrative_fallback" (or returns ok=False if fallback disabled).
- Clearly separates energy-charge estimate from fixed charges, electricity duty, and rebates.
- Does NOT claim to be an ML prediction (the ML model predicts from net-meter readings).
"""

from __future__ import annotations

import html
from dataclasses import dataclass
from typing import Any

# Illustrative fallbacks — used ONLY when no active published policy record is supplied/effective
_FALLBACK_OERC_SLABS: list[tuple[str, float, float]] = [
    ("0–50 units", 50.0, 2.90),
    ("51–200 units", 150.0, 4.70),
    ("201–400 units", 200.0, 5.70),
    ("401+ units", float("inf"), 6.10),
]
_FALLBACK_CFA = {"kw_1": 30_000.0, "kw_2": 60_000.0, "kw_3_to_10_cap": 78_000.0}
_FALLBACK_CO2_KG_PER_KWH = 0.675
TREE_CO2_KG_PER_YEAR = 21.0  # Illustrative rule-of-thumb absorption per mature tree/year

SEASONAL_MULTIPLIERS = {
    "Jan": 0.96, "Feb": 1.06, "Mar": 1.18, "Apr": 1.22,
    "May": 1.18, "Jun": 0.90, "Jul": 0.74, "Aug": 0.76,
    "Sep": 0.86, "Oct": 1.02, "Nov": 1.08, "Dec": 1.04,
}


def _extract_slabs(policy_context: dict[str, Any] | None) -> tuple[list[tuple[str, float, float]], str, str, float | None, dict[str, Any]]:
    """Return (slabs, source_label, status, fixed_rate_per_kw, raw_val)."""
    pol = (policy_context or {}).get("oerc_lt_domestic_slabs")
    if pol and isinstance(pol.get("value"), dict) and pol["value"].get("slabs"):
        val = pol["value"]
        slabs: list[tuple[str, float, float]] = []
        for s in val["slabs"]:
            w = s.get("width")
            width = float("inf") if w is None else float(w)
            slabs.append((str(s.get("range", "Slab")), width, float(s["rate_inr"])))
        label = f"{pol.get('doc_ref') or pol.get('title')} (v{pol.get('version', '?')}, eff. {pol.get('effective_from', '')})"
        fixed = float(val["fixed_charge_per_kw_inr"]) if val.get("fixed_charge_per_kw_inr") is not None else None
        return slabs, label, "verified_policy", fixed, val
    return (
        _FALLBACK_OERC_SLABS,
        "Illustrative fallback slabs (no currently effective published OERC tariff record found)",
        "illustrative_fallback",
        None,
        {},
    )


def _extract_cfa(policy_context: dict[str, Any] | None) -> tuple[dict[str, float] | None, str, str]:
    pol = (policy_context or {}).get("pm_surya_ghar_cfa")
    if pol and isinstance(pol.get("value"), dict):
        v = pol["value"]
        if all(k in v for k in ("kw_1", "kw_2", "kw_3_to_10_cap")):
            return (
                {
                    "kw_1": float(v["kw_1"]),
                    "kw_2": float(v["kw_2"]),
                    "kw_3_to_10_cap": float(v["kw_3_to_10_cap"]),
                },
                f"{pol.get('doc_ref') or pol.get('title')} (v{pol.get('version', '?')}, verified {pol.get('last_verified', '')})",
                "verified_policy",
            )
    if policy_context is not None:
        # Registry was explicitly checked and no active published CFA exists — NEVER apply stale subsidy!
        return (
            None,
            "No currently effective published PM Surya Ghar CFA policy record found — verification required.",
            "unavailable",
        )
    return (
        _FALLBACK_CFA,
        "Illustrative fallback CFA (PM Surya Ghar General States — policy registry not passed)",
        "illustrative_fallback",
    )


def _extract_co2(policy_context: dict[str, Any] | None) -> tuple[float, str, str]:
    pol = (policy_context or {}).get("cea_co2_factor")
    if pol and isinstance(pol.get("value"), dict) and pol["value"].get("kg_co2_per_kwh"):
        val = float(pol["value"]["kg_co2_per_kwh"])
        return (
            val,
            f"{pol.get('doc_ref') or pol.get('title')} ({val:.3f} kg CO₂/kWh)",
            "verified_policy",
        )
    return (
        _FALLBACK_CO2_KG_PER_KWH,
        f"Illustrative fallback emission factor ({_FALLBACK_CO2_KG_PER_KWH:.3f} kg CO₂/kWh)",
        "illustrative_fallback",
    )


def _extract_export_default(policy_context: dict[str, Any] | None) -> float:
    pol = (policy_context or {}).get("odisha_net_metering")
    if pol and isinstance(pol.get("value"), dict) and pol["value"].get("default_excess_export_credit_inr") is not None:
        return max(0.0, float(pol["value"]["default_excess_export_credit_inr"]))
    return 0.0


def calculate_oerc_slab_breakdown(
    units_kwh: float,
    slabs: list[tuple[str, float, float]] | None = None,
) -> list[dict[str, Any]]:
    use_slabs = slabs or _FALLBACK_OERC_SLABS
    remaining = max(0.0, float(units_kwh))
    rows: list[dict[str, Any]] = []
    for label, width, rate in use_slabs:
        used = min(remaining, width)
        rows.append({
            "slab": label,
            "units_kwh": round(used, 1),
            "rate_inr": rate,
            "charge_inr": round(used * rate, 2),
        })
        remaining = max(0.0, remaining - used)
    return rows


def calculate_oerc_domestic_bill(units_kwh: float, policy_context: dict[str, Any] | None = None) -> float:
    slabs, _, _, _, _ = _extract_slabs(policy_context)
    return round(sum(r["charge_inr"] for r in calculate_oerc_slab_breakdown(units_kwh, slabs=slabs)), 2)


def calculate_pm_surya_ghar_cfa(
    capacity_kw: float,
    consumer_category: str = "Residential",
    policy_context: dict[str, Any] | None = None,
) -> float:
    if consumer_category != "Residential" or capacity_kw <= 0:
        return 0.0
    cfa, _, _ = _extract_cfa(policy_context)
    if cfa is None:
        return 0.0
    if capacity_kw <= 1.0:
        return round(capacity_kw * cfa["kw_1"], 0)
    if capacity_kw <= 2.0:
        return round(cfa["kw_1"] + (capacity_kw - 1.0) * (cfa["kw_2"] - cfa["kw_1"]), 0)
    if capacity_kw <= 3.0:
        return round(cfa["kw_2"] + (capacity_kw - 2.0) * (cfa["kw_3_to_10_cap"] - cfa["kw_2"]), 0)
    return round(cfa["kw_3_to_10_cap"], 0)


def recommend_system_size_kw(monthly_consumption_kwh: float, specific_yield_kwh_per_kw_month: float) -> float:
    if monthly_consumption_kwh <= 0 or specific_yield_kwh_per_kw_month <= 0:
        return 0.0
    raw_kw = monthly_consumption_kwh / specific_yield_kwh_per_kw_month
    return float(min(max(1.0, round(raw_kw * 2) / 2), 10.0))


def calculate_monthly_emi(principal_inr: float, annual_rate_pct: float, tenure_years: int) -> float:
    if principal_inr <= 0 or tenure_years <= 0:
        return 0.0
    n = int(tenure_years * 12)
    r = (annual_rate_pct / 100.0) / 12.0
    if r <= 0:
        return round(principal_inr / n, 0)
    emi = principal_inr * r * ((1 + r) ** n) / (((1 + r) ** n) - 1)
    return round(emi, 0)


@dataclass
class AdvisorInputs:
    monthly_consumption_kwh: float
    tariff_inr_per_kwh: float
    location_circle: str
    capacity_kw: float
    consumer_category: str = "Residential"
    specific_yield_kwh_per_kw_month: float = 120.0
    system_cost_inr_per_kw: float = 60_000.0
    export_tariff_inr_per_kwh: float = 0.0
    tariff_mode: str = "oerc_slabs"
    degradation_pct_per_year: float = 0.5
    tariff_escalation_pct_per_year: float = 0.0
    loan_interest_pct: float = 7.0
    loan_tenure_years: int = 5
    sanctioned_load_kw: float | None = None


def calculate_solar_estimate(
    inputs: AdvisorInputs,
    policy_context: dict[str, Any] | None = None,
    allow_illustrative_fallback: bool = True,
) -> dict[str, Any]:
    missing: list[str] = []
    if inputs.monthly_consumption_kwh <= 0:
        missing.append("monthly electricity consumption (> 0 kWh)")
    if inputs.tariff_mode == "flat" and inputs.tariff_inr_per_kwh <= 0:
        missing.append("electricity tariff (> 0 ₹/kWh)")
    if inputs.capacity_kw <= 0:
        missing.append("proposed solar capacity (> 0 kW)")
    if inputs.specific_yield_kwh_per_kw_month <= 0:
        missing.append("estimated specific yield (> 0 kWh/kWp/month)")
    if inputs.system_cost_inr_per_kw <= 0:
        missing.append("installed system cost (> 0 ₹/kW)")

    if missing:
        return {"ok": False, "status": "invalid_inputs", "missing_inputs": missing}

    slabs, tariff_source_label, tariff_status, fixed_rate_per_kw, tariff_val = _extract_slabs(policy_context)
    cfa_cfg, cfa_source_label, cfa_status = _extract_cfa(policy_context)
    co2_factor, co2_source_label, co2_status = _extract_co2(policy_context)
    default_export_rate = _extract_export_default(policy_context)

    use_oerc = inputs.tariff_mode == "oerc_slabs" and inputs.consumer_category == "Residential"
    policy_warnings: list[str] = []

    if use_oerc and tariff_status != "verified_policy":
        if not allow_illustrative_fallback:
            return {
                "ok": False,
                "status": "verification_required",
                "missing_inputs": ["active published OERC tariff policy"],
            }
        policy_warnings.append(
            "No currently effective published OERC tariff order found for the selected date — energy-charge estimate uses clearly labelled illustrative fallback slabs."
        )
    if inputs.consumer_category == "Residential" and cfa_status != "verified_policy":
        policy_warnings.append(cfa_source_label)
    if co2_status != "verified_policy":
        policy_warnings.append(f"CO₂ factor uses illustrative fallback ({co2_factor:.3f} kg CO₂/kWh).")

    est_monthly_gen = inputs.capacity_kw * inputs.specific_yield_kwh_per_kw_month
    est_yearly_gen = est_monthly_gen * 12.0

    offset_kwh = min(est_monthly_gen, inputs.monthly_consumption_kwh)
    excess_kwh = max(0.0, est_monthly_gen - inputs.monthly_consumption_kwh)
    net_grid_units = max(0.0, inputs.monthly_consumption_kwh - est_monthly_gen)
    slab_comparison: list[dict[str, Any]] = []

    if use_oerc:
        before_slabs = calculate_oerc_slab_breakdown(inputs.monthly_consumption_kwh, slabs=slabs)
        after_slabs = calculate_oerc_slab_breakdown(net_grid_units, slabs=slabs)
        bill_before = sum(r["charge_inr"] for r in before_slabs)
        bill_after = sum(r["charge_inr"] for r in after_slabs)
        for b, a in zip(before_slabs, after_slabs):
            slab_comparison.append({
                "slab": b["slab"],
                "rate_inr": b["rate_inr"],
                "before_units": b["units_kwh"],
                "after_units": a["units_kwh"],
                "before_inr": b["charge_inr"],
                "after_inr": a["charge_inr"],
            })
        effective_tariff = bill_before / inputs.monthly_consumption_kwh
        export_rate = inputs.export_tariff_inr_per_kwh if inputs.export_tariff_inr_per_kwh > 0 else default_export_rate
        est_monthly_savings = (bill_before - bill_after) + excess_kwh * export_rate
        tag = "verified policy" if tariff_status == "verified_policy" else "illustrative fallback"
        tariff_label = f"OERC progressive slabs ({tag}, eff. ₹{effective_tariff:.2f}/kWh energy charge)"
    else:
        effective_tariff = inputs.tariff_inr_per_kwh
        bill_before = inputs.monthly_consumption_kwh * effective_tariff
        bill_after = net_grid_units * effective_tariff
        export_rate = inputs.export_tariff_inr_per_kwh if inputs.export_tariff_inr_per_kwh > 0 else effective_tariff
        est_monthly_savings = offset_kwh * effective_tariff + excess_kwh * export_rate
        tariff_label = f"Custom flat rate (₹{effective_tariff:.2f}/kWh energy charge assumption)"

    # Transparent electricity bill component breakdown
    fixed_charge_inr: float | None = None
    if use_oerc and fixed_rate_per_kw is not None and inputs.sanctioned_load_kw and inputs.sanctioned_load_kw > 0:
        fixed_charge_inr = round(fixed_rate_per_kw * inputs.sanctioned_load_kw, 0)

    prompt_reb = tariff_val.get("prompt_payment_rebate_inr_per_kwh")
    dig_reb = tariff_val.get("digital_payment_rebate_pct")
    ebill_reb = tariff_val.get("ebill_rebate_inr")
    if prompt_reb is not None or dig_reb is not None:
        rebates_note = (
            f"Excluded from conservative savings — active OERC order lists prompt payment ₹{prompt_reb}/kWh, "
            f"digital {dig_reb}%, e-bill ₹{ebill_reb}/bill (depends on timely digital payment)."
        )
    else:
        rebates_note = "Excluded — rebates depend on active tariff order and payment behaviour."

    bill_breakdown = {
        "basis": "energy_charge_only",
        "complete_bill_available": False,
        "energy_charge_before_inr": round(bill_before, 0),
        "energy_charge_after_inr": round(bill_after, 0),
        "fixed_charge_per_kw_inr": fixed_rate_per_kw if use_oerc else None,
        "sanctioned_load_kw": inputs.sanctioned_load_kw,
        "fixed_charge_before_inr": fixed_charge_inr,
        "fixed_charge_after_inr": fixed_charge_inr,
        "electricity_duty_note": (
            "Excluded — electricity duty and regulatory surcharges vary by tariff category and active Odisha notifications."
        ),
        "rebates_note": rebates_note,
        "total_bill_with_fixed_before_inr": round(bill_before + fixed_charge_inr, 0) if fixed_charge_inr is not None else None,
        "total_bill_with_fixed_after_inr": round(bill_after + fixed_charge_inr, 0) if fixed_charge_inr is not None else None,
        "savings_basis": "Estimated energy-charge offset only (NOT an exact total electricity bill or guaranteed saving).",
    }

    est_yearly_savings = est_monthly_savings * 12.0
    gross_cost = inputs.capacity_kw * inputs.system_cost_inr_per_kw
    cfa_subsidy = calculate_pm_surya_ghar_cfa(inputs.capacity_kw, inputs.consumer_category, policy_context=policy_context)
    net_cost = max(0.0, gross_cost - cfa_subsidy)
    payback_years = (net_cost / est_yearly_savings) if est_yearly_savings > 0 else None
    bill_coverage_pct = min(100.0, (est_monthly_gen / inputs.monthly_consumption_kwh) * 100.0)
    recommended_kw = recommend_system_size_kw(inputs.monthly_consumption_kwh, inputs.specific_yield_kwh_per_kw_month)

    annual_co2_tonnes = (est_yearly_gen * co2_factor) / 1000.0
    equiv_trees = (est_yearly_gen * co2_factor) / TREE_CO2_KG_PER_YEAR

    deg = max(0.0, inputs.degradation_pct_per_year) / 100.0
    esc = max(0.0, inputs.tariff_escalation_pct_per_year) / 100.0
    cashflow_25y: list[dict[str, Any]] = [{
        "year": 0, "annual_savings_inr": 0.0, "cumulative_savings_inr": 0.0,
        "net_cost_inr": round(net_cost, 0), "net_position_inr": round(-net_cost, 0),
        "annual_gen_kwh": 0.0,
    }]
    cum_sav = 0.0
    cum_gen = 0.0
    for yr in range(1, 26):
        yr_factor = ((1.0 - deg) ** (yr - 1)) * ((1.0 + esc) ** (yr - 1))
        yr_gen = est_yearly_gen * ((1.0 - deg) ** (yr - 1))
        yr_sav = est_yearly_savings * yr_factor
        cum_sav += yr_sav
        cum_gen += yr_gen
        cashflow_25y.append({
            "year": yr,
            "annual_savings_inr": round(yr_sav, 0),
            "cumulative_savings_inr": round(cum_sav, 0),
            "net_cost_inr": round(net_cost, 0),
            "net_position_inr": round(cum_sav - net_cost, 0),
            "annual_gen_kwh": round(yr_gen, 0),
        })
    lifetime_net_profit = cum_sav - net_cost
    lifetime_co2_tonnes = (cum_gen * co2_factor) / 1000.0

    raw_sum = sum(SEASONAL_MULTIPLIERS.values())
    monthly_profile = [
        {
            "month": m,
            "est_generation_kwh": round(est_yearly_gen * (w / raw_sum), 1),
            "consumption_kwh": round(inputs.monthly_consumption_kwh, 1),
        }
        for m, w in SEASONAL_MULTIPLIERS.items()
    ]

    monthly_emi = calculate_monthly_emi(net_cost, inputs.loan_interest_pct, inputs.loan_tenure_years)
    net_monthly_cashflow_loan = est_monthly_savings - monthly_emi

    cfa_slabs = (
        [
            {"capacity": "1 kW", "cfa_inr": int(cfa_cfg["kw_1"])},
            {"capacity": "2 kW", "cfa_inr": int(cfa_cfg["kw_2"])},
            {"capacity": "3 kW to 10 kW (capped at 3 kW)", "cfa_inr": int(cfa_cfg["kw_3_to_10_cap"])},
        ]
        if cfa_cfg is not None
        else []
    )
    overall_pol_status = (
        "verified_policy"
        if (tariff_status == "verified_policy" or not use_oerc)
        and (cfa_status == "verified_policy" or inputs.consumer_category != "Residential")
        and co2_status == "verified_policy"
        else ("unavailable" if cfa_status == "unavailable" and inputs.consumer_category == "Residential" else "illustrative_fallback")
    )

    return {
        "ok": True,
        "policy_status": overall_pol_status,
        "policy_warnings": policy_warnings,
        "inputs": {
            "monthly_consumption_kwh": inputs.monthly_consumption_kwh,
            "tariff_inr_per_kwh": round(effective_tariff, 2),
            "tariff_mode": "oerc_slabs" if use_oerc else "flat",
            "tariff_label": tariff_label,
            "location_circle": inputs.location_circle,
            "capacity_kw": inputs.capacity_kw,
            "consumer_category": inputs.consumer_category,
            "specific_yield_kwh_per_kw_month": inputs.specific_yield_kwh_per_kw_month,
            "system_cost_inr_per_kw": inputs.system_cost_inr_per_kw,
            "export_tariff_inr_per_kwh": export_rate,
            "degradation_pct_per_year": inputs.degradation_pct_per_year,
            "tariff_escalation_pct_per_year": inputs.tariff_escalation_pct_per_year,
            "loan_interest_pct": inputs.loan_interest_pct,
            "loan_tenure_years": inputs.loan_tenure_years,
            "sanctioned_load_kw": inputs.sanctioned_load_kw,
        },
        "outputs": {
            "est_monthly_gen_kwh": round(est_monthly_gen, 1),
            "est_yearly_gen_kwh": round(est_yearly_gen, 0),
            "bill_before_inr": round(bill_before, 0),
            "bill_after_inr": round(bill_after, 0),
            "offset_kwh_per_month": round(offset_kwh, 1),
            "excess_kwh_per_month": round(excess_kwh, 1),
            "bill_coverage_pct": round(bill_coverage_pct, 1),
            "recommended_capacity_kw": recommended_kw,
            "est_monthly_savings_inr": round(est_monthly_savings, 0),
            "est_yearly_savings_inr": round(est_yearly_savings, 0),
            "gross_system_cost_inr": round(gross_cost, 0),
            "central_subsidy_inr": round(cfa_subsidy, 0),
            "net_system_cost_inr": round(net_cost, 0),
            "payback_years": round(payback_years, 2) if payback_years is not None else None,
            "annual_co2_tonnes": round(annual_co2_tonnes, 2),
            "lifetime_co2_tonnes": round(lifetime_co2_tonnes, 1),
            "equiv_trees_per_year": round(equiv_trees, 0),
            "lifetime_savings_25y_inr": round(cum_sav, 0),
            "lifetime_net_profit_25y_inr": round(lifetime_net_profit, 0),
            "monthly_emi_inr": round(monthly_emi, 0),
            "net_monthly_during_loan_inr": round(net_monthly_cashflow_loan, 0),
        },
        "bill_breakdown": bill_breakdown,
        "slab_comparison": slab_comparison,
        "monthly_profile": monthly_profile,
        "cashflow_10y": cashflow_25y[:11],
        "cashflow_25y": cashflow_25y,
        "subsidy_info": {
            "scheme": "PM Surya Ghar: Muft Bijli Yojana",
            "status": cfa_status,
            "source": cfa_source_label,
            "eligible": bool(inputs.consumer_category == "Residential" and cfa_cfg is not None),
            "slabs": cfa_slabs,
            "state_topup_note": (
                "No Odisha state-level top-up amount is applied here (pending direct official OREDA/DoE PDF verification). "
                "Confirm eligibility & active notifications on pmsuryaghar.gov.in or with OREDA."
            ),
            "loan_note": "Illustrative EMI only — loan approval & interest rates are set by banks and are not guaranteed.",
        },
        "assumptions": [
            f"Specific yield of {inputs.specific_yield_kwh_per_kw_month:.0f} kWh/kWp/month is a user-editable engineering estimate (not an ML prediction).",
            f"Installed cost of ₹{inputs.system_cost_inr_per_kw:,.0f}/kW is an illustrative assumption; obtain actual quotes from empanelled vendors.",
            "Energy-charge estimate only: excludes electricity duty, surcharges, and rebates; fixed charges (MMFC) are NOT offset by rooftop solar.",
            (
                f"In OERC slab mode, excess generation above monthly usage is credited at ₹{export_rate:.2f}/kWh"
                + (" (conservative ₹0 default unless you enter an active DISCOM export rate)." if export_rate == 0 else ".")
                if use_oerc
                else f"In custom flat mode, excess generation above monthly usage is credited at ₹{export_rate:.2f}/kWh."
            ),
            f"25-year view assumes {inputs.degradation_pct_per_year:.1f}%/yr panel degradation and {inputs.tariff_escalation_pct_per_year:.1f}%/yr tariff escalation (both editable).",
            "Simple payback excludes loan interest, maintenance, and inverter replacement. Savings, loan terms, and subsidy eligibility are indicative estimates — never guarantees.",
            f"CO₂ offset uses {co2_source_label}. Tree equivalence (~21 kg CO₂/tree/yr) is illustrative.",
            f"Tariff source: {tariff_source_label}.",
        ],
    }


def build_scenario_comparison(
    base_inputs: AdvisorInputs,
    policy_context: dict[str, Any] | None = None,
) -> list[dict[str, Any]]:
    sizes = sorted({1.0, 2.0, 3.0, 4.0, 5.0, float(base_inputs.capacity_kw)})
    rows: list[dict[str, Any]] = []
    for kw in sizes:
        inp = AdvisorInputs(**{**base_inputs.__dict__, "capacity_kw": kw})
        r = calculate_solar_estimate(inp, policy_context=policy_context)
        if not r["ok"]:
            continue
        o = r["outputs"]
        rows.append({
            "Capacity (kW)": kw,
            "Est. Gen (kWh/mo)": o["est_monthly_gen_kwh"],
            "Usage Offset (%)": o["bill_coverage_pct"],
            "Monthly Savings (₹)": o["est_monthly_savings_inr"],
            "Central CFA (₹)": o["central_subsidy_inr"],
            "Net Cost (₹)": o["net_system_cost_inr"],
            "Payback (yrs)": o["payback_years"],
            "CO₂ Saved (t/yr)": o["annual_co2_tonnes"],
        })
    return rows


def build_advisor_report_html(res: dict[str, Any]) -> str:
    inp = res["inputs"]
    out = res["outputs"]
    bb = res.get("bill_breakdown", {})
    pb = f"{out['payback_years']} years" if out["payback_years"] is not None else "N/A"
    assumptions_li = "".join(f"<li>{html.escape(a)}</li>" for a in res["assumptions"])
    warnings_html = (
        "".join(f"<li>{html.escape(w)}</li>" for w in res.get("policy_warnings", []))
    )
    warn_block = (
        f'<div class="warn"><strong>Policy Verification Alerts:</strong><ul>{warnings_html}</ul></div>'
        if warnings_html
        else ""
    )
    fixed_row = (
        f"<tr><td>Fixed Charge (MMFC, NOT offset by solar)</td><td>₹{bb['fixed_charge_before_inr']:,.0f}/mo ({bb['sanctioned_load_kw']:.1f} kW × ₹{bb['fixed_charge_per_kw_inr']:.0f}/kW)</td></tr>"
        if bb.get("fixed_charge_before_inr") is not None
        else "<tr><td>Fixed Charge (MMFC)</td><td>Excluded — sanctioned load (kW) not supplied</td></tr>"
    )
    return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="UTF-8"><title>Rooftop Solar Feasibility Estimate</title>
<style>
  body {{ font-family: Inter, Segoe UI, Arial, sans-serif; color:#172B4D; max-width:800px; margin:28px auto; padding:0 18px; }}
  h1 {{ color:#102A43; margin-bottom:4px; }}
  .badge {{ display:inline-block; background:#FEF5E6; color:#9A6008; padding:3px 10px; border-radius:99px; font-size:12px; font-weight:700; }}
  table {{ width:100%; border-collapse:collapse; margin:16px 0; }}
  th, td {{ border:1px solid #E3E9F0; padding:9px 12px; text-align:left; font-size:13.5px; }}
  th {{ background:#102A43; color:#fff; }}
  .note {{ background:#FEF5E6; border-left:4px solid #F5A623; padding:10px 14px; font-size:12.5px; margin-top:14px; }}
  .warn {{ background:#FEF2F2; border-left:4px solid #D64545; padding:10px 14px; font-size:12.5px; margin-top:14px; color:#7F1D1D; }}
</style></head><body>
<h1>Household Rooftop Solar Feasibility Summary</h1>
<span class="badge">ILLUSTRATIVE ESTIMATE — ENERGY-CHARGE OFFSET ONLY (NOT AN ML PREDICTION)</span>
<p><strong>Location:</strong> {html.escape(str(inp['location_circle']))} &nbsp;|&nbsp;
<strong>Category:</strong> {html.escape(str(inp['consumer_category']))} &nbsp;|&nbsp;
<strong>Policy Status:</strong> {html.escape(str(res.get('policy_status', 'unknown')))}<br/>
<strong>Tariff Basis:</strong> {html.escape(str(inp['tariff_label']))}</p>
{warn_block}
<table>
  <tr><th>Component / Metric</th><th>Indicative Value</th></tr>
  <tr><td>Monthly Electricity Usage</td><td>{inp['monthly_consumption_kwh']:,.0f} kWh / month</td></tr>
  <tr><td>Proposed Solar System Size</td><td>{inp['capacity_kw']:.1f} kW (usage rule-of-thumb: {out['recommended_capacity_kw']:.1f} kW)</td></tr>
  <tr><td>Estimated Solar Generation</td><td>{out['est_monthly_gen_kwh']:,.1f} kWh/mo ({out['est_yearly_gen_kwh']:,.0f} kWh/yr)</td></tr>
  <tr><td>Energy-Charge Estimate (Before → After)</td><td>₹{out['bill_before_inr']:,.0f} → ₹{out['bill_after_inr']:,.0f} <em>(NOT total bill)</em></td></tr>
  {fixed_row}
  <tr><td>Electricity Duty &amp; Surcharges</td><td>{html.escape(str(bb.get('electricity_duty_note', 'Excluded')))}</td></tr>
  <tr><td>Rebates &amp; Adjustments</td><td>{html.escape(str(bb.get('rebates_note', 'Excluded')))}</td></tr>
  <tr><td>Est. Energy-Charge Savings</td><td>₹{out['est_monthly_savings_inr']:,.0f}/mo (₹{out['est_yearly_savings_inr']:,.0f}/yr — not guaranteed)</td></tr>
  <tr><td>Gross System Cost (Assumed)</td><td>₹{out['gross_system_cost_inr']:,.0f}</td></tr>
  <tr><td>PM Surya Ghar Central CFA (Policy Registry)</td><td>₹{out['central_subsidy_inr']:,.0f} ({html.escape(str(res['subsidy_info'].get('status', 'unknown')))})</td></tr>
  <tr><td>Net System Cost After CFA</td><td>₹{out['net_system_cost_inr']:,.0f}</td></tr>
  <tr><td>Simple Payback Period (Indicative)</td><td>{pb}</td></tr>
  <tr><td>Estimated CO₂ Avoided</td><td>{out['annual_co2_tonnes']:.2f} tonnes/year ({out['lifetime_co2_tonnes']:.1f} t over 25 yrs)</td></tr>
  <tr><td>25-Year Cumulative Net Position</td><td>₹{out['lifetime_net_profit_25y_inr']:,.0f}</td></tr>
</table>
<div class="note"><strong>Assumptions, Sources &amp; Limitations:</strong><ul>{assumptions_li}</ul></div>
<p style="font-size:12px;color:#52647A;">Generated by SolarSaathi 2.1 (Team: The Blackouts, Adani University). Indicative estimate only — not a guaranteed total electricity bill, saving, loan approval, or subsidy payout.</p>
</body></html>"""
